"""Persisted chat orchestration: deterministic route, authorized evidence and safe SSE."""
from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass
import logging
from anyio import CancelScope
from uuid import UUID

from src.core.services.agent.agent_service import AgentError, AgentService
from src.core.services.chat.chat_identity_service import ChatIdentity
from src.core.services.conversation.conversation_service import ConversationService
from src.core.services.rag.rag_service import RagRetrievalError, RagService
from src.core.services.scenario_router.scenario_router_service import ScenarioRouterService
from src.core.services.scenarios.scenario_contracts import SCENARIO_INPUTS, ReligiousResult
from src.core.services.scenarios.scenario_service import ScenarioService
from src.infrastructure.di.inject import inject
from src.infrastructure.providers.llm.llama_cpp_provider import LlamaCppProvider, LlmStreamError
from src.infrastructure.utils.config_reader import ConfigReader


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ChatEvent:
    name: str
    payload: dict


_MESSAGES = {
    "LLM_BUSY": "The local model is busy; retry later.",
    "LLM_TIMEOUT": "The local model timed out.",
    "LLM_UNAVAILABLE": "The local model is unavailable.",
    "LLM_BAD_RESPONSE": "The local model returned an invalid response.",
    "LLM_EMPTY_RESPONSE": "The local model returned no text.",
    "OUTPUT_LIMIT": "The response exceeded the configured limit.",
    "RETRIEVAL_UNAVAILABLE": "Authorized knowledge retrieval is temporarily unavailable.",
    "PERSISTENCE_UNAVAILABLE": "The conversation could not be saved.",
    "AGENT_BUSY": "The agent is busy; retry later.",
    "AGENT_TIMEOUT": "The agent workflow timed out.",
    "AGENT_TOOL_TIMEOUT": "An authorized tool timed out.",
    "AGENT_TOOL_FAILED": "An authorized tool failed.",
    "AGENT_TOOL_DENIED": "This agent tool is not permitted.",
    "AGENT_INVALID_TOOL": "The model selected an unavailable tool.",
    "AGENT_INVALID_ARGUMENTS": "The model supplied invalid tool arguments.",
    "AGENT_INVALID_DECISION": "The model returned an invalid tool decision.",
    "AGENT_TOOL_SCHEMA_CONFLICT": "The available tools have incompatible input schemas.",
    "AGENT_LIMIT": "The agent reached its workflow limit.",
    "AGENT_REPEATED_CALL": "The agent repeated a tool call.",
    "AGENT_TOOL_OUTPUT_LIMIT": "An authorized tool result exceeded the size limit.",
    "AGENT_CONTEXT_LIMIT": "The agent context exceeded its size limit.",
}


@inject
class ChatService:
    def __init__(
        self, llama_cpp_provider: LlamaCppProvider, config_reader: ConfigReader,
        conversation_service: ConversationService, scenario_router_service: ScenarioRouterService,
        rag_service: RagService, agent_service: AgentService,
    ) -> None:
        self._provider = llama_cpp_provider
        self._conversations = conversation_service
        self._router = scenario_router_service
        self._rag = rag_service
        self._agent = agent_service
        self._max_output_chars = int(config_reader.get("llm.max_output_chars", 8192))
        self._history_budget = int(config_reader.get("llm.history_token_budget", 256))
        if not 1 <= self._max_output_chars <= 65536:
            raise ValueError("llm.max_output_chars must be between 1 and 65536")
        if not 0 <= self._history_budget <= 4096:
            raise ValueError("llm.history_token_budget must be between 0 and 4096")

    async def start_async(
        self, message: str, identity: ChatIdentity, conversation_id: str | None,
        scenario: str | None = None,
    ) -> tuple[str, str]:
        # Authorize before allocating a new conversation or assistant message.
        self._router.route(scenario, identity)
        return await self._conversations.start_exchange_async(message, identity, conversation_id)

    async def _recent_history_async(self, history: list[dict[str, str]]) -> list[dict[str, str]]:
        """Keep a chronological suffix of complete exchanges within the history budget."""
        if not history or not self._history_budget:
            return []
        if len(history) % 2 or any(
            item.get("role") != ("user" if index % 2 == 0 else "assistant")
            or not isinstance(item.get("content"), str)
            for index, item in enumerate(history)
        ):
            logger.warning("Ignoring malformed conversation history")
            return []

        contents = [item["content"] for item in history]
        counts = await self._provider.count_text_tokens_async(contents)
        source = "tokenizer"
        if counts is None:
            # Older/unavailable tokenizer: conservative byte-based fallback, not an
            # exact token count. Do not silently relax the configured history limit.
            counts = [len(content.encode("utf-8")) for content in contents]
            source = "utf8_fallback"
            logger.warning("History tokenizer unavailable; using conservative byte budget")
        # Reserve space for role labels and chat-template markers. This is a
        # history-only estimate, not the exact length of the full rendered prompt.
        costs = [count + 8 for count in counts]
        remaining = self._history_budget
        start = len(history)
        while start >= 2:
            cost = costs[start - 2] + costs[start - 1]
            if cost > remaining:
                break
            remaining -= cost
            start -= 2
        logger.info(
            "History selected: available_messages=%d selected_messages=%d budget=%d used=%d source=%s",
            len(history), len(history) - start, self._history_budget,
            self._history_budget - remaining, source,
        )
        return history[start:]

    async def stream_async(
        self, message: str, request_id: UUID, message_id: UUID,
        conversation_id: UUID, identity: ChatIdentity, scenario: str | None = None,
        scenario_input: dict | None = None, scenario_service: ScenarioService | None = None,
    ) -> AsyncIterator[ChatEvent]:
        chunks: list[str] = []
        chars = 0
        status: str | None = None
        iterator = None
        response_type = "direct_generated"
        structured_result: dict | None = None
        try:
            route = self._router.route(scenario, identity)
            yield ChatEvent("message_start", {
                "request_id": str(request_id), "message_id": str(message_id),
                "conversation_id": str(conversation_id), "role": "assistant",
                "scenario": route.scenario, "route": route.path,
            })
            history = await self._conversations.prior_context_async(str(message_id), identity)
            if route.scenario == "religious_qa":
                if scenario_service is None:
                    raise RuntimeError("Scenario service unavailable")
                decision = await scenario_service.religious_async(identity, message)
                response_type = decision.response_type
                structured_result = ReligiousResult.model_validate({
                    "scenario": "religious_qa", "response_type": response_type,
                    "sources": list(decision.sources), "pending_id": decision.pending_id,
                }).model_dump(mode="json")
                if decision.sources:
                    documents = [item for item in decision.sources if "document_id" in item]
                    references = [item for item in decision.sources if "document_id" not in item]
                    yield ChatEvent("sources", {"documents": documents, "references": references})
                yield ChatEvent("scenario_result", {"result": structured_result})
                if response_type == "rag_generated":
                    history = await self._recent_history_async(history)
                    iterator = self._provider.stream_chat_async(
                        message, history=history, system_prompt=self._rag.SYSTEM_PROMPT,
                        evidence=decision.evidence,
                    )
                else:
                    if len(decision.answer) > self._max_output_chars:
                        raise LlmStreamError("OUTPUT_LIMIT")
                    chunks.append(decision.answer)
                    chars += len(decision.answer)
                    yield ChatEvent("delta", {"text": decision.answer})
            elif route.scenario in SCENARIO_INPUTS:
                response_type = "agent_generated"
                if scenario_service is None:
                    raise RuntimeError("Scenario service unavailable")
                iterator = self._agent.run_scenario_async(
                    message, scenario_input or {}, identity, route.scenario, scenario_service,
                )
                async for agent_event in iterator:
                    if agent_event.name == "scenario_result":
                        structured_result = agent_event.payload["result"]
                    if agent_event.name == "delta":
                        delta = agent_event.payload["text"]
                        chars += len(delta)
                        if chars > self._max_output_chars:
                            raise LlmStreamError("OUTPUT_LIMIT")
                        chunks.append(delta)
                    yield ChatEvent(agent_event.name, agent_event.payload)
            elif route.path == "rag":
                context = await self._rag.prepare_async(identity, message)
                if context.sources:
                    yield ChatEvent("sources", {"documents": list(context.sources)})
                    response_type = "rag_generated"
                    history = await self._recent_history_async(history)
                    iterator = self._provider.stream_chat_async(
                        message, history=history, system_prompt=self._rag.SYSTEM_PROMPT,
                        evidence=context.evidence,
                    )
                else:
                    response_type = "insufficient_evidence"
                    text = self._rag.INSUFFICIENT_MESSAGE
                    if len(text) > self._max_output_chars:
                        raise LlmStreamError("OUTPUT_LIMIT")
                    chunks.append(text)
                    chars += len(text)
                    yield ChatEvent("delta", {"text": text})
            elif route.path == "agent":
                response_type = "agent_generated"
                history = await self._recent_history_async(history)
                iterator = self._agent.run_async(message, history, identity, route.scenario)
                async for agent_event in iterator:
                    if agent_event.name == "delta":
                        delta = agent_event.payload["text"]
                        chars += len(delta)
                        if chars > self._max_output_chars:
                            raise LlmStreamError("OUTPUT_LIMIT")
                        chunks.append(delta)
                    yield ChatEvent(agent_event.name, agent_event.payload)
            else:
                history = await self._recent_history_async(history)
                iterator = (self._provider.stream_chat_async(message, history=history)
                            if history else self._provider.stream_chat_async(message))
            if iterator is not None and route.path != "agent":
                async for delta in iterator:
                    chars += len(delta)
                    if chars > self._max_output_chars:
                        raise LlmStreamError("OUTPUT_LIMIT")
                    chunks.append(delta)
                    yield ChatEvent("delta", {"text": delta})
            if chars == 0:
                raise LlmStreamError("LLM_EMPTY_RESPONSE")
            if structured_result is None:
                saved = await self._conversations.finalize_async(
                    str(message_id), identity, "completed", "".join(chunks))
            else:
                saved = await self._conversations.finalize_async(
                    str(message_id), identity, "completed", "".join(chunks),
                    scenario_payload=structured_result)
            if not saved:
                raise RuntimeError("Terminal transition rejected")
            status = "completed"
            yield ChatEvent("message_end", {
                "request_id": str(request_id), "message_id": str(message_id),
                "status": status, "response_type": response_type,
            })
        except (LlmStreamError, RagRetrievalError, AgentError) as exc:
            code = exc.code if isinstance(exc, (LlmStreamError, AgentError)) else "RETRIEVAL_UNAVAILABLE"
            if code not in _MESSAGES:
                code = "LLM_UNAVAILABLE"
            try:
                if not await self._conversations.finalize_async(str(message_id), identity, "failed", "".join(chunks)):
                    raise RuntimeError("Terminal transition rejected")
                status = "failed"
            except Exception:
                code = "PERSISTENCE_UNAVAILABLE"
            yield ChatEvent("error", {
                "code": code, "message": _MESSAGES[code],
                "request_id": str(request_id), "message_id": str(message_id),
            })
            yield ChatEvent("message_end", {
                "request_id": str(request_id), "message_id": str(message_id), "status": "failed",
            })
        except Exception:
            try:
                if await self._conversations.finalize_async(str(message_id), identity, "failed", "".join(chunks)):
                    status = "failed"
            except Exception:
                pass
            yield ChatEvent("error", {
                "code": "PERSISTENCE_UNAVAILABLE", "message": _MESSAGES["PERSISTENCE_UNAVAILABLE"],
                "request_id": str(request_id), "message_id": str(message_id),
            })
            yield ChatEvent("message_end", {
                "request_id": str(request_id), "message_id": str(message_id), "status": "failed",
            })
        finally:
            # Shield terminal persistence and upstream LLM cleanup on disconnect.
            with CancelScope(shield=True):
                try:
                    if status is None:
                        try:
                            await self._conversations.finalize_async(
                                str(message_id), identity, "cancelled", "".join(chunks)
                            )
                        except Exception:
                            pass
                finally:
                    if iterator is not None:
                        await iterator.aclose()
