from urllib.parse import urlsplit

import httpx
from langchain_openai import ChatOpenAI
from openai import APIStatusError, APITimeoutError

from app.core.config import Settings
from app.core.exceptions import AppError

TRANSIENT = {429, 500, 502, 503, 504}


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
        raw = (
            self.settings.agentguard_llm_base_url.get_secret_value().strip().rstrip("/")
        )
        try:
            url = urlsplit(raw)
            secure = url.scheme == "https" or (
                url.scheme == "http"
                and url.hostname in {"localhost", "127.0.0.1", "::1"}
            )
            if (
                secure
                and url.hostname
                and not (url.username or url.password or url.query or url.fragment)
                and not url.path.endswith("/chat/completions")
            ):
                if (
                    self.settings.agentguard_llm_provider != "deepseek"
                    or url.hostname
                    in {"api.deepseek.com", "localhost", "127.0.0.1", "::1"}
                ):
                    return raw
        except ValueError:
            pass
        raise AppError("LLM_INVALID_ENDPOINT", "模型服务地址配置无效。", 503)

    def require(self, selected=None):
        if not self.credential or not self.credential.get_secret_value().strip():
            raise AppError("LLM_KEY_MISSING", "未配置模型服务密钥。", 503)
        if not self.settings.agentguard_llm_model.strip():
            raise AppError("LLM_MODEL_MISSING", "未配置对话模型名称。", 503)
        if selected and selected != self.settings.agentguard_llm_model:
            raise AppError("LLM_MODEL_NOT_ALLOWED", "所选模型未登记。", 422)
        return self.endpoint

    @property
    def credential(self):
        settings = self.settings
        if settings.agentguard_llm_api_key:
            return settings.agentguard_llm_api_key
        if settings.agentguard_llm_provider == "deepseek":
            return settings.deepseek_api_key or settings.openai_api_key
        return settings.openai_api_key

    def metadata(self) -> dict:
        s = self.settings
        return {
            "provider": s.agentguard_llm_provider,
            "model": s.agentguard_llm_model or None,
            "stream": s.agentguard_llm_stream_enabled,
            "tools": s.agentguard_llm_tool_enabled
            and s.agentguard_llm_thinking_mode == "disabled",
            "structured": s.agentguard_llm_json_enabled,
            "thinking": s.agentguard_llm_thinking_mode,
        }

    def get_chat_model(self, request):
        endpoint = self.require(request.model)
        s = self.settings
        if self._model is None:
            self._transport = httpx.AsyncClient(
                timeout=s.agentguard_llm_timeout, follow_redirects=False
            )
            options = {}
            if s.agentguard_llm_provider == "deepseek":
                options["extra_body"] = {
                    "thinking": {"type": s.agentguard_llm_thinking_mode}
                }
            self._model = ChatOpenAI(
                model=s.agentguard_llm_model,
                api_key=self.credential,
                base_url=endpoint,
                max_retries=0,
                use_responses_api=False,
                stream_usage=True,
                http_async_client=self._transport,
                **options,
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
        try:
            endpoint = self.require()
            if probe:
                async with httpx.AsyncClient(
                    timeout=min(15, self.settings.agentguard_llm_timeout),
                    follow_redirects=False,
                ) as client:
                    key = self.credential.get_secret_value()
                    response = await client.get(
                        endpoint + "/models", headers={"Authorization": f"Bearer {key}"}
                    )
                    response.raise_for_status()
                    models = response.json().get("data", [])
                    if not any(item.get("id") == data["model"] for item in models):
                        raise AppError(
                            "LLM_MODEL_UNAVAILABLE", "配置的模型未出现在模型目录。", 503
                        )
            return {**data, "status": "ready", "probed": probe}
        except Exception as error:
            problem = failure(error)
            return {
                **data,
                "status": "unavailable",
                "probed": probe,
                "code": problem.code,
                "message": problem.message,
            }

    async def close(self):
        if self._transport:
            await self._transport.aclose()
