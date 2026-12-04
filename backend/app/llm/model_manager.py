from urllib.parse import urlsplit

import httpx
from langchain_openai import ChatOpenAI
from openai import APIStatusError, APITimeoutError

from app.core.config import Settings
from app.core.exceptions import AppError

TRANSIENT = {429, 500, 502, 503, 504}
API_PROVIDER = "openai_compatible"
MISSING_CONFIGURATION = {"LLM_KEY_MISSING", "LLM_BASE_URL_MISSING", "LLM_MODEL_MISSING"}


def failure(error: Exception) -> AppError:
    if isinstance(error, AppError):
        return error
    if isinstance(error, APITimeoutError | TimeoutError | httpx.TimeoutException):
        return AppError("LLM_TIMEOUT", "模型服务请求超时。", 504)
    if isinstance(error, APIStatusError | httpx.HTTPStatusError):
        status = error.response.status_code
        if status in {401, 403}:
            return AppError("LLM_AUTH_FAILED", "模型服务拒绝凭证。", 502)
        if status == 429:
            return AppError("LLM_RATE_LIMIT", "模型服务限流。", 429)
        if status == 404:
            return AppError("LLM_MODEL_UNAVAILABLE", "模型或 API 地址无法使用。", 502)
        if status in TRANSIENT:
            return AppError("LLM_UPSTREAM_FAILURE", "模型服务暂时不可用。", 503)
        if status in {400, 413, 422}:
            code = getattr(error, "code", "")
            if (
                code in {"context_length_exceeded", "max_tokens_exceeded"}
                or status == 413
            ):
                return AppError("LLM_TOKEN_LIMIT", "模型输入超出 Token 限额。", 422)
            return AppError(
                "LLM_UPSTREAM_REJECTED", "模型服务拒绝参数或能力组合。", 502
            )
        return AppError("LLM_UPSTREAM_FAILURE", "模型服务请求失败。", 502)
    return AppError("LLM_CONNECTION_FAILED", "无法完成模型服务请求。", 502)


class ModelManager:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._model = None
        self._transport = None

    @property
    def endpoint(self) -> str:
        base_url = self.settings.openai_base_url
        raw = base_url.get_secret_value().strip().rstrip("/") if base_url else ""
        if not raw:
            raise AppError("LLM_BASE_URL_MISSING", "请设置 OPENAI_BASE_URL。", 503)
        try:
            url = urlsplit(raw)
            port = url.port
            secure = url.scheme == "https" or (
                url.scheme == "http"
                and url.hostname in {"localhost", "127.0.0.1", "::1"}
            )
            if (
                secure
                and url.hostname
                and (port is None or port > 0)
                and url.username is None
                and url.password is None
                and not (url.query or url.fragment)
                and not any(
                    character.isspace() or ord(character) < 32 for character in raw
                )
                and not url.path.endswith("/chat/completions")
            ):
                return raw
        except ValueError:
            pass
        raise AppError(
            "LLM_INVALID_ENDPOINT", "OPENAI_BASE_URL 不是有效的 API 根地址。", 503
        )

    def require(self, selected=None):
        if not self.credential or not self.credential.get_secret_value().strip():
            raise AppError("LLM_KEY_MISSING", "请设置 OPENAI_API_KEY。", 503)
        endpoint = self.endpoint
        if not self.settings.openai_model.strip():
            raise AppError("LLM_MODEL_MISSING", "请设置 OPENAI_MODEL。", 503)
        if selected and selected != self.settings.openai_model:
            raise AppError("LLM_MODEL_NOT_ALLOWED", "所选模型未登记。", 422)
        return endpoint

    @property
    def credential(self):
        return self.settings.openai_api_key

    def metadata(self) -> dict:
        s = self.settings
        return {
            "provider": API_PROVIDER,
            "model": s.openai_model or None,
            "stream": s.agentguard_llm_stream_enabled,
            "tools": s.agentguard_llm_tool_enabled,
            "structured": s.agentguard_llm_json_enabled,
            "thinking": None,
            "capabilities_verified": False,
        }

    def get_chat_model(self, request):
        endpoint = self.require(request.model)
        s = self.settings
        if self._model is None:
            self._transport = httpx.AsyncClient(
                timeout=s.agentguard_llm_timeout,
                follow_redirects=False,
                trust_env=s.agentguard_llm_use_system_proxy,
            )
            self._model = ChatOpenAI(
                model=s.openai_model,
                api_key=self.credential,
                base_url=endpoint,
                max_retries=0,
                use_responses_api=False,
                stream_usage=True,
                openai_proxy=None,
                http_async_client=self._transport,
            )
        overrides = request.overrides
        return self._model.bind(
            temperature=s.agentguard_llm_temperature
            if overrides.temperature is None
            else overrides.temperature,
            max_tokens=min(
                overrides.max_tokens or s.agentguard_llm_max_tokens,
                s.agentguard_llm_max_tokens,
            ),
        )

    def get_streaming_model(self, request):
        self.require_capability("stream")
        return self.get_chat_model(request)

    def require_capability(self, kind):
        if not self.metadata()[kind]:
            raise AppError(
                "LLM_CAPABILITY_UNAVAILABLE", "所选模型配置未开放此能力。", 409
            )

    def get_tool_model(self, request, tools):
        self.require_capability("tools")
        configured = self.get_chat_model(request)
        return self._model.bind_tools(tools, tool_choice="auto", **configured.kwargs)

    def get_function_structured_model(self, request, schema):
        self.require_capability("tools")
        configured = self.get_chat_model(request)
        return self._model.with_structured_output(
            schema,
            method="function_calling",
            include_raw=True,
            **configured.kwargs,
        )

    async def health(self, probe: bool) -> dict:
        data = self.metadata()
        probed = False
        try:
            endpoint = self.require()
            if probe:
                async with httpx.AsyncClient(
                    timeout=min(15, self.settings.agentguard_llm_timeout),
                    follow_redirects=False,
                    trust_env=self.settings.agentguard_llm_use_system_proxy,
                ) as client:
                    key = self.credential.get_secret_value()
                    probed = True
                    response = await client.get(
                        endpoint + "/models", headers={"Authorization": f"Bearer {key}"}
                    )
                    response.raise_for_status()
                    models = response.json().get("data", [])
                    if not any(item.get("id") == data["model"] for item in models):
                        raise AppError(
                            "LLM_MODEL_UNAVAILABLE", "配置的模型未出现在模型目录。", 503
                        )
            return {**data, "status": "ready", "probed": probed}
        except Exception as error:
            problem = failure(error)
            return {
                **data,
                "status": "unavailable",
                "probed": probed,
                "code": problem.code,
                "message": problem.message,
            }

    async def close(self):
        if self._transport:
            await self._transport.aclose()
