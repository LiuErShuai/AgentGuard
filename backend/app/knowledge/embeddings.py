import math
import re
import unicodedata
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from threading import Lock
from time import sleep
from typing import Protocol
from urllib.parse import urlsplit

import httpx

from app.core.config import Settings
from app.core.exceptions import AppError
from app.knowledge.loaders import digest

TERM = re.compile(r"[a-z0-9]+|[\u3400-\u9fff]+")
TRANSIENT = {408, 429, 500, 502, 503, 504}
MAX_INPUT = 5000
ONNX_LOCK = Lock()


def terms(text: str) -> list[str]:
    split = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", unicodedata.normalize("NFKC", text))
    return TERM.findall(split.casefold())


@dataclass(frozen=True, slots=True)
class ModelInfo:
    provider: str
    model: str
    dimension: int
    version: str
    normalization: str = "l2"
    endpoint: str = ""

    @property
    def key(self) -> str:
        return digest(repr(asdict(self)))


class EmbeddingProvider(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...
    def embed_query(self, text: str) -> list[float]: ...
    def get_model_info(self) -> ModelInfo: ...


def invalid_vector() -> AppError:
    return AppError("EMBEDDING_INVALID_VECTOR", "向量模型返回了无效数量或维度。", 502)


def model_info(settings: Settings) -> ModelInfo:
    role = settings.agentguard_embedding_provider
    model = settings.agentguard_embedding_model.strip()
    dimension = settings.agentguard_embedding_dimension
    version = settings.agentguard_embedding_model_version.strip()
    if role == "local":
        return ModelInfo(role, "agentguard-feature-hash", dimension, version or "1")
    if role == "onnx":
        if model not in {"", "all-MiniLM-L6-v2"} or dimension != 384:
            raise AppError(
                "EMBEDDING_CONFIG_INVALID",
                "ONNX 本地模型需要 all-MiniLM-L6-v2 和 384 维。",
                503,
            )
        return ModelInfo(role, "all-MiniLM-L6-v2", 384, version or "chroma-1.5.9")
    endpoint = (
        settings.agentguard_embedding_base_url.get_secret_value().rstrip("/")
        if settings.agentguard_embedding_base_url
        else ""
    )
    try:
        url = urlsplit(endpoint)
        safe_transport = url.scheme == "https" or (
            url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1", "::1"}
        )
        permitted = (
            safe_transport
            and url.hostname
            and not url.username
            and not url.password
            and not url.query
            and not url.fragment
            and "deepseek.com" not in url.hostname
        )
    except ValueError:
        permitted = False
    if (
        not permitted
        or not model
        or not version
        or not settings.agentguard_embedding_api_key
    ):
        raise AppError(
            "EMBEDDING_CONFIG_INVALID",
            "请配置独立的 Embedding 服务地址、密钥、模型和版本。",
            503,
        )
    return ModelInfo(role, model, dimension, version, endpoint=endpoint)


@lru_cache(maxsize=1)
def onnx_model(cache_dir: Path):
    from chromadb.utils.embedding_functions.onnx_mini_lm_l6_v2 import ONNXMiniLM_L6_V2

    class LocalModel(ONNXMiniLM_L6_V2):
        DOWNLOAD_PATH = cache_dir / "models" / "all-MiniLM-L6-v2"

    return LocalModel(preferred_providers=["CPUExecutionProvider"])


class Provider:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.info = model_info(settings)

    def get_model_info(self) -> ModelInfo:
        return self.info

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts or any(
            not value.strip() or len(value) > MAX_INPUT for value in texts
        ):
            raise AppError(
                "EMBEDDING_INVALID_TEXT", "向量输入为空或超过长度上限。", 422
            )
        if self.info.provider == "local":
            vectors = [self.local(text) for text in texts]
        elif self.info.provider == "onnx":
            try:
                with ONNX_LOCK:
                    vectors = onnx_model(self.settings.agentguard_chroma_dir)(texts)
            except Exception as error:
                raise AppError(
                    "EMBEDDING_LOCAL_UNAVAILABLE", "无法加载本地 ONNX 模型。", 503
                ) from error
        else:
            vectors = self.remote(texts)
        try:
            if len(vectors) != len(texts):
                raise invalid_vector()
            result = []
            for raw in vectors:
                values = [float(value) for value in raw]
                if len(values) != self.info.dimension or not all(
                    map(math.isfinite, values)
                ):
                    raise invalid_vector()
                magnitude = math.hypot(*values)
                if not magnitude or not math.isfinite(magnitude):
                    raise invalid_vector()
                result.append([value / magnitude for value in values])
            return result
        except (TypeError, ValueError, OverflowError) as error:
            raise invalid_vector() from error

    def local(self, text: str) -> list[float]:
        vector = [0.0] * self.info.dimension
        tokens = terms(text) or [text.casefold()]
        for term in tokens:
            feature = int(digest(term)[:8], 16)
            vector[feature % self.info.dimension] += 1
            if len(term) > 2:
                for offset in range(len(term) - 1):
                    feature = int(digest(term[offset : offset + 2])[:8], 16)
                    vector[feature % self.info.dimension] += 0.22
        return vector

    def remote(self, texts: list[str]):
        secret = self.settings.agentguard_embedding_api_key
        assert secret is not None
        with httpx.Client(
            timeout=self.settings.agentguard_embedding_timeout, trust_env=False
        ) as client:
            for attempt in range(self.settings.agentguard_embedding_max_retries + 1):
                try:
                    response = client.post(
                        self.info.endpoint + "/embeddings",
                        headers={
                            "Authorization": "Bearer " + secret.get_secret_value()
                        },
                        json={
                            "model": self.info.model,
                            "input": texts,
                            "encoding_format": "float",
                        },
                    )
                    if response.is_success:
                        try:
                            data = sorted(
                                response.json()["data"], key=lambda item: item["index"]
                            )
                            if [item["index"] for item in data] != list(
                                range(len(texts))
                            ):
                                raise invalid_vector()
                            return [item["embedding"] for item in data]
                        except (ValueError, KeyError, TypeError) as error:
                            raise invalid_vector() from error
                    if response.status_code not in TRANSIENT:
                        raise AppError(
                            "EMBEDDING_REJECTED",
                            "Embedding 服务拒绝请求，请检查模型配置。",
                            502,
                        )
                except (httpx.TimeoutException, httpx.NetworkError):
                    pass
                if attempt < self.settings.agentguard_embedding_max_retries:
                    sleep(min(2**attempt * 0.25, 4))
        raise AppError(
            "EMBEDDING_UNAVAILABLE", "Embedding 服务超时、限流或暂不可用。", 503
        )
