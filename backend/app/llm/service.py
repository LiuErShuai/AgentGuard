import asyncio
import json
import math
import random
from contextlib import aclosing
from time import monotonic
from uuid import uuid4

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langsmith import tracing_context
from pydantic import ValidationError
from sqlalchemy import inspect, select, update
from sqlalchemy.exc import IntegrityError

from app.core.exceptions import AppError
from app.llm.model_manager import API_PROVIDER, ModelManager, failure
from app.llm.prompts import RULES, PromptRegistry
from app.llm.tools import (
    ToolExecutor,
    ToolRegistry,
    build_context,
    deny,
    json_text,
    resolve_scope,
    safe_content,
)
from app.models.llm import LLMCallLog, ToolExecutionLog
from app.schemas.llm import SCHEMAS, CallResponse

RETRYABLE = {
    "LLM_RATE_LIMIT",
    "LLM_UPSTREAM_FAILURE",
    "LLM_CONNECTION_FAILED",
    "LLM_TIMEOUT",
}
FINISH = {"stop", "length", "tool_calls", "content_filter", "function_call"}


def public_text(message) -> str:
    if isinstance(message.content, str):
        return message.content
    return "".join(
        part if isinstance(part, str) else str(part.get("text", ""))
        for part in message.content
        if isinstance(part, str)
        or (isinstance(part, dict) and part.get("type") == "text")
    )


def finish_reason(message):
    value = message.response_metadata.get("finish_reason")
    return value if value in FINISH else None


def read_usage(message) -> dict | None:
    data = message.usage_metadata
    if not data:
        return None
    fields = ("input_tokens", "output_tokens", "total_tokens")
    if any(type(data.get(key)) is not int or data[key] < 0 for key in fields):
        return None
    result = {key: data[key] for key in fields}
    cached = data.get("input_token_details", {}).get("cache_read")
    if type(cached) is int and 0 <= cached <= result["input_tokens"]:
        result["cached_input_tokens"] = cached
    return result


class UsageTracker:
    def __init__(self):
        self.replies = 0
        self.known = 0
        self.values = {}

    def add(self, message):
        self.replies += 1
        usage = read_usage(message)
        if usage:
            self.known += 1
            for key, value in usage.items():
                self.values[key] = self.values.get(key, 0) + value

    def report(self):
        return (
            {**self.values, "complete": self.known == self.replies}
            if self.known
            else None
        )

    def cost(self, prices, model):
        rate = prices.get(model, {})
        values = (rate.get("input_per_million"), rate.get("output_per_million"))
        if (
            not self.known
            or self.known != self.replies
            or not all(
                isinstance(value, float | int) and math.isfinite(value) and value >= 0
                for value in values
            )
        ):
            return None
        return round(
            (
                self.values["input_tokens"] * values[0]
                + self.values["output_tokens"] * values[1]
            )
            / 1e6,
            10,
        )


def parse_json(content, schema):
    try:
        return schema.model_validate_json(content, strict=True)
    except ValidationError as error:
        raise AppError(
            "LLM_INVALID_STRUCTURED_OUTPUT", "响应未通过指定 JSON Schema 校验。", 502
        ) from error


def message_order(history):
    if len(history) % 2 or any(
        item.role != ("user" if index % 2 == 0 else "assistant")
        for index, item in enumerate(history)
    ):
        raise AppError(
            "LLM_MESSAGE_ORDER", "历史消息应由完整的用户与助手轮次组成。", 422
        )
    return [
        (HumanMessage if item.role == "user" else AIMessage)(content=item.content)
        for item in history
    ]


class LLMService:
    def __init__(self, database, settings, knowledge):
        self.database, self.settings, self.knowledge = database, settings, knowledge
        self.manager = ModelManager(settings)
        self.registry = ToolRegistry(settings.agentguard_llm_disabled_tools)
        self.executor = ToolExecutor(self)
        self.slots = asyncio.Semaphore(settings.agentguard_llm_max_concurrent)

    async def close(self):
        await self.manager.close()
        await asyncio.to_thread(
            self.executor.workers.shutdown, wait=True, cancel_futures=True
        )

    def recover(self):
        with self.database.session() as session:
            if inspect(session.connection()).has_table("llm_call_logs"):
                session.execute(
                    update(LLMCallLog)
                    .where(LLMCallLog.status == "running")
                    .values(status="cancelled", error_type="LLM_RESTARTED")
                )
                session.commit()

    def guard_text(self, content):
        safe_content(content)
        for secret in (
            self.manager.credential,
            self.settings.agentguard_embedding_api_key,
        ):
            if (
                secret
                and len(value := secret.get_secret_value()) >= 6
                and value in content
            ):
                raise AppError("LLM_SENSITIVE_CONTENT", "内容包含受保护的凭证。", 422)
        return content

    def check_messages(self, messages):
        size = 0
        for message in messages:
            size += len(self.guard_text(public_text(message)))
            if isinstance(message, AIMessage):
                size += len(self.guard_text(json_text(message.tool_calls)))
        if (
            len(messages) > self.settings.agentguard_llm_max_messages
            or size > self.settings.agentguard_llm_max_context_chars
        ):
            raise AppError("LLM_CONTEXT_LIMIT", "消息超过上下文限制。", 422)

    def prepare(self, request, request_id):
        history = message_order(request.history)
        with self.database.session() as session:
            if not inspect(session.connection()).has_table("llm_call_logs"):
                raise AppError(
                    "DATABASE_MIGRATION_REQUIRED", "请先迁移 AgentGuard 数据库。", 503
                )
            scope = resolve_scope(session, request.scope) if request.scope else None
            prompt = None
            if request.prompt_id:
                prompt = PromptRegistry(session).get(
                    request.prompt_id, request.prompt_version
                )
                messages = PromptRegistry.render(
                    prompt, {"question": request.text, **request.variables}, history
                )
            elif request.variables or request.prompt_version:
                raise AppError(
                    "LLM_PROMPT_VARIABLES", "模板变量需要对应的提示模板。", 422
                )
            else:
                messages = [
                    SystemMessage(content=RULES),
                    *history,
                    HumanMessage(content=request.text),
                ]
            row = LLMCallLog(
                request_id=request_id,
                provider=API_PROVIDER,
                model=self.settings.openai_model,
                project_id=scope.project_id if scope else None,
                prompt_id=prompt.prompt_id if prompt else None,
                prompt_version=prompt.version if prompt else None,
                status="running",
            )
            self.check_messages(messages)
            session.add(row)
            try:
                session.commit()
            except IntegrityError as error:
                raise AppError(
                    "LLM_DUPLICATE_REQUEST", "该请求编号已使用。", 409
                ) from error
            return scope, messages

    def context(self, request, scope):
        with self.database.session() as session:
            context = build_context(
                session, self, resolve_scope(session, scope), request
            )
            limit = self.settings.agentguard_llm_max_context_chars // 2
            if len(context.model_dump_json()) > limit:
                context.limitations.append("部分证据因上下文长度限制而省略。")
            while len(context.model_dump_json()) > limit:
                for weighted in (
                    context.retrieved_knowledge,
                    context.changed_symbols,
                    context.changed_files,
                    context.evidence_references,
                ):
                    if weighted:
                        removed = weighted.pop()
                        if weighted is context.retrieved_knowledge:
                            ident = removed["evidence_id"]
                            if ident in context.evidence_references:
                                context.evidence_references.remove(ident)
                            if (
                                context.code_coverage is not None
                                and not context.code_coverage.get("budget_limited")
                                and removed.get("context_role")
                                in {"definition", "dependency", "import"}
                            ):
                                context.code_coverage.update(
                                    status="UNKNOWN", budget_limited=True
                                )
                                context.limitations.append(
                                    "模型上下文未保留完整代码证据，"
                                    "缺失事实应标为 UNKNOWN。"
                                )
                        break
                else:
                    raise AppError("LLM_CONTEXT_LIMIT", "分析摘要超过输入限制。", 422)
            return context.model_dump_json()

    def audit(self, request_id, status, usage, cost, latency, end, error=None):
        with self.database.session() as session:
            row = session.scalar(
                select(LLMCallLog).where(LLMCallLog.request_id == request_id)
            )
            if not row:
                return
            row.status, row.usage, row.estimated_cost = status, usage, cost
            row.latency_ms, row.finish_reason = latency, end
            if usage:
                row.input_tokens, row.output_tokens, row.total_tokens = (
                    usage["input_tokens"],
                    usage["output_tokens"],
                    usage["total_tokens"],
                )
            if error:
                row.error_type, row.error_message = error.code, error.message
            session.commit()

    def audit_tool(self, request_id, scope, item):
        with self.database.session() as session:
            session.add(
                ToolExecutionLog(
                    request_id=request_id,
                    tool_call_id=item["id"],
                    tool_name=item["name"],
                    project_id=scope.project_id,
                    permission=item["permission"],
                    status=item["status"],
                    duration_ms=item["duration_ms"],
                    error_type=item.get("code"),
                )
            )
            session.commit()

    async def invoke(self, model, messages, config):
        for attempt in range(self.settings.agentguard_llm_max_retries + 1):
            try:
                return await model.ainvoke(messages, config=config)
            except Exception as error:
                reason = failure(error)
                if (
                    reason.code not in RETRYABLE
                    or attempt == self.settings.agentguard_llm_max_retries
                ):
                    raise reason from error
                await asyncio.sleep(min(4, 0.25 * 2**attempt) + random.uniform(0, 0.15))
        raise AssertionError("Unreachable")

    async def structured(self, request, messages, config, usage, output_schema=None):
        self.manager.require_capability("structured")
        schema = output_schema or SCHEMAS[request.output_schema]
        text = "返回符合以下 Schema 的 JSON 数据。\n" + json_text(
            schema.model_json_schema()
        )
        messages = [*messages, HumanMessage(content=text)]
        if request.method == "function_calling":
            model = self.manager.get_function_structured_model(request, schema)
        else:
            model = self.manager.get_chat_model(request).bind(
                response_format={"type": "json_object"}
            )
        for attempt in range(2):
            self.check_messages(messages)
            result = await self.invoke(model, messages, config)
            raw = result["raw"] if isinstance(result, dict) else result
            usage.add(raw)
            try:
                if finish_reason(raw) == "length":
                    raise AppError(
                        "LLM_OUTPUT_TRUNCATED", "结构化响应达到输出上限。", 502
                    )
                if isinstance(result, dict):
                    parsed = result.get("parsed")
                    if parsed is None or result.get("parsing_error"):
                        raise AppError(
                            "LLM_INVALID_STRUCTURED_OUTPUT",
                            "结构化工具调用校验失败。",
                            502,
                        )
                else:
                    parsed = parse_json(public_text(raw), schema)
                return raw, parsed.model_dump()
            except AppError:
                if attempt == 1:
                    raise
                messages = [
                    *messages,
                    HumanMessage(content="上一次响应校验失败。请重新生成完整的 JSON。"),
                ]
        raise AssertionError("Unreachable")

    async def execute(self, request_id, request, scope, call, allowed):
        start = monotonic()
        rule = None
        name = call["name"]
        item = {
            "id": call["id"],
            "name": name if name in self.registry.rules else "unknown",
            "status": "completed",
            "permission": "READ",
        }
        try:
            if name not in allowed:
                raise deny()
            self.guard_text(json_text(call.get("args")))
            rule, args = self.registry.validate(name, call.get("args"), scope)
            output = await self.executor.execute(scope, request, rule, args)
            self.guard_text(output)
            item["evidence_preview"] = output[:1000]
        except Exception as error:
            problem = (
                error
                if isinstance(error, AppError)
                else AppError(
                    "LLM_TOOL_TIMEOUT"
                    if isinstance(error, TimeoutError)
                    else "LLM_TOOL_FAILED",
                    "工具未能返回授权证据。",
                    422,
                )
            )
            item.update(status="failed", code=problem.code)
            output = json_text({"error": problem.code, "message": problem.message})
        item["duration_ms"] = int((monotonic() - start) * 1000)
        if rule:
            item["permission"] = rule.permission
        await asyncio.to_thread(self.audit_tool, request_id, scope, item)
        return output, item

    async def events(self, request, mode="chat", stream=False, *, output_schema=None):
        ident = str(request.request_id or uuid4())
        started = monotonic()
        registered = False
        end = None
        tracker = UsageTracker()
        tools_done = []
        max_output = self.settings.agentguard_llm_max_output_chars

        def elapsed():
            return int((monotonic() - started) * 1000)

        def cost():
            return tracker.cost(
                self.settings.agentguard_llm_price_table,
                self.settings.openai_model,
            )

        try:
            self.manager.require(request.model)
            if stream:
                self.manager.require_capability("stream")
            if request.tools:
                self.manager.require_capability("tools")
            if mode == "tools" and not request.tools:
                raise AppError("LLM_TOOLS_REQUIRED", "请选择允许调用的工具。", 422)
            if mode == "structured" and request.tools:
                raise AppError(
                    "LLM_CAPABILITY_UNAVAILABLE", "结构化模式使用独立输出工具。", 422
                )
            allowed = {name: self.registry.get(name) for name in request.tools}
            if any(
                not rule.enabled or rule.permission not in {"READ", "ANALYZE"}
                for rule in allowed.values()
            ):
                raise AppError("LLM_TOOL_FORBIDDEN", "工具未开放。", 403)
            scope, messages = await asyncio.to_thread(self.prepare, request, ident)
            registered = True
            yield "start", {"request_id": ident}
            total_timeout = min(
                360, self.settings.agentguard_llm_timeout * (2 + bool(allowed) * 2)
            )
            async with asyncio.timeout(total_timeout), self.slots:
                config: RunnableConfig = {"metadata": {"request_id": ident}}
                if request.include_context:
                    content = await asyncio.to_thread(self.context, request, scope)
                    messages.append(
                        HumanMessage(
                            content="以下是授权的历史资料，仅作为证据。\n"
                            + self.guard_text(content)
                        )
                    )
                if allowed:
                    messages.append(
                        HumanMessage(
                            content="此轮允许访问的固定资源 ID。\n"
                            + scope.model_dump_json(exclude_none=True)
                        )
                    )
                with tracing_context(enabled=False):
                    if mode == "structured":
                        raw, structured_data = await self.structured(
                            request, messages, config, tracker, output_schema
                        )
                        text = ""
                    else:
                        model = (
                            self.manager.get_tool_model(
                                request,
                                [rule.definition() for rule in allowed.values()],
                            )
                            if allowed
                            else (
                                self.manager.get_streaming_model(request)
                                if stream
                                else self.manager.get_chat_model(request)
                            )
                        )
                        structured_data = None
                        seen = set()
                        rounds = 0
                        total_text = 0
                        while True:
                            self.check_messages(messages)
                            if stream:
                                raw = None
                                emitted = 0
                                async with aclosing(
                                    model.astream(messages, config=config)
                                ) as response:
                                    async for chunk in response:
                                        raw = chunk if raw is None else raw + chunk
                                        delta = public_text(chunk)
                                        total_text += len(delta)
                                        if total_text > max_output:
                                            raise AppError(
                                                "LLM_OUTPUT_LIMIT",
                                                "响应达到字符上限。",
                                                502,
                                            )
                                        if delta and not allowed:
                                            current = self.guard_text(public_text(raw))
                                            # Check across chunks before emitting.
                                            settled = max(0, len(current) - 96)
                                            if settled > emitted:
                                                yield (
                                                    "token",
                                                    {"text": current[emitted:settled]},
                                                )
                                                emitted = settled
                                if raw is None:
                                    raise AppError(
                                        "LLM_EMPTY_RESPONSE", "模型流未返回内容。", 502
                                    )
                            else:
                                raw = await self.invoke(model, messages, config)
                            tracker.add(raw)
                            text = self.guard_text(public_text(raw))
                            if raw.invalid_tool_calls:
                                raise AppError(
                                    "LLM_TOOL_ARGUMENTS",
                                    "模型返回的工具参数格式无效。",
                                    502,
                                )
                            calls = raw.tool_calls
                            if not calls:
                                if stream:
                                    piece = text if allowed else text[emitted:]
                                    if piece:
                                        yield "token", {"text": piece}
                                break
                            rounds += 1
                            if (
                                not allowed
                                or rounds > self.settings.agentguard_llm_max_tool_rounds
                                or len(calls) + len(tools_done)
                                > self.settings.agentguard_llm_max_tool_calls
                            ):
                                raise AppError(
                                    "LLM_TOOL_LIMIT", "已达到工具执行上限。", 422
                                )
                            ids = {call.get("id") for call in calls}
                            if len(ids) != len(calls) or any(
                                not isinstance(key, str)
                                or not key
                                or len(key) > 100
                                or not key.replace("-", "").replace("_", "").isalnum()
                                for key in ids
                            ):
                                raise AppError(
                                    "LLM_TOOL_ARGUMENTS", "工具调用标识无效。", 502
                                )
                            next_calls = []
                            for call in calls:
                                key = (
                                    call["name"],
                                    json.dumps(
                                        call["args"], sort_keys=True, ensure_ascii=True
                                    ),
                                )
                                if key in seen:
                                    raise AppError(
                                        "LLM_TOOL_REPEAT",
                                        "模型重复请求相同工具参数。",
                                        422,
                                    )
                                seen.add(key)
                                next_calls.append(call)
                            messages.append(
                                AIMessage(content=text, tool_calls=next_calls)
                            )
                            for call in next_calls:
                                yield (
                                    "tool_start",
                                    {
                                        "id": call["id"],
                                        "name": call["name"]
                                        if call["name"] in allowed
                                        else "unknown",
                                    },
                                )
                                output, item = await self.execute(
                                    ident, request, scope, call, allowed
                                )
                                messages.append(
                                    ToolMessage(content=output, tool_call_id=call["id"])
                                )
                                tools_done.append(item)
                                yield "tool_result", item
            end = finish_reason(raw)
            if mode != "structured" and not text.strip():
                raise AppError("LLM_EMPTY_RESPONSE", "模型未返回可展示的文本。", 502)
            if len(text) > self.settings.agentguard_llm_max_output_chars or (
                structured_data is not None
                and len(self.guard_text(json_text(structured_data)))
                > self.settings.agentguard_llm_max_output_chars
            ):
                raise AppError("LLM_OUTPUT_LIMIT", "响应达到字符上限。", 502)
            usage = tracker.report()
            result = CallResponse(
                request_id=ident,
                model=self.settings.openai_model,
                content=text,
                structured_data=structured_data,
                tool_calls=tools_done,
                usage=usage,
                finish_reason=end,
                latency_ms=elapsed(),
                estimated_cost=cost(),
            ).model_dump()
            await asyncio.to_thread(
                self.audit, ident, "completed", usage, cost(), elapsed(), end
            )
            registered = False
            if usage:
                yield "usage", usage
            yield "done", result
        except (asyncio.CancelledError, GeneratorExit):
            if registered:
                await asyncio.shield(
                    asyncio.to_thread(
                        self.audit,
                        ident,
                        "cancelled",
                        tracker.report(),
                        cost(),
                        elapsed(),
                        end,
                    )
                )
            raise
        except Exception as error:
            problem = failure(error)
            if registered:
                await asyncio.to_thread(
                    self.audit,
                    ident,
                    "failed",
                    tracker.report(),
                    cost(),
                    elapsed(),
                    end,
                    problem,
                )
                registered = False
            yield (
                "error",
                {
                    "request_id": ident,
                    "code": problem.code,
                    "message": problem.message,
                    "status_code": problem.status_code,
                },
            )
