"""Regression tests: stream lifecycle, sanitized failures and durable terminal state."""
from uuid import uuid4

import anyio
import pytest

from src.core.services.chat.chat_identity_service import ChatIdentity
from src.core.services.chat.chat_service import ChatService
from src.core.services.scenario_router.scenario_router_service import ScenarioRouterService
from src.infrastructure.providers.llm.llama_cpp_provider import LlmStreamError


class Config:
    def get(self, key, default=None):
        return default


class StreamProvider:
    def __init__(self, deltas=(), code=None):
        self.deltas = deltas
        self.code = code

    async def stream_chat_async(self, message, history=None):
        assert message == "سلام"
        for delta in self.deltas:
            yield delta
        if self.code:
            raise LlmStreamError(self.code)


class ConversationStub:
    def __init__(self):
        self.results = []

    async def prior_context_async(self, message_id, identity):
        return []

    async def finalize_async(self, message_id, identity, status, content):
        self.results.append((status, content))
        return True


IDENTITY = ChatIdentity("synthetic", "public")


async def get_events_async(provider, config=None):
    conversations = ConversationStub()
    events = [event async for event in ChatService(provider, config or Config(), conversations, ScenarioRouterService(), None, None).stream_async(
        "سلام", uuid4(), uuid4(), uuid4(), IDENTITY
    )]
    return events, conversations


@pytest.mark.asyncio
async def test_completed_stream_is_durable_and_contains_real_conversation_id():
    events, conversations = await get_events_async(StreamProvider(["سلام", " دنیا"]))
    assert [event.name for event in events] == ["message_start", "delta", "delta", "message_end"]
    assert events[0].payload["conversation_id"] is not None
    assert events[-1].payload["status"] == "completed"
    assert conversations.results == [("completed", "سلام دنیا")]


@pytest.mark.asyncio
@pytest.mark.parametrize("code", ["LLM_TIMEOUT", "LLM_BAD_RESPONSE", "LLM_UNAVAILABLE", "LLM_BUSY"])
async def test_service_failure_is_sanitized_and_terminal_once(code):
    events, conversations = await get_events_async(StreamProvider(["partial"], code))
    assert [e.name for e in events] == ["message_start", "delta", "error", "message_end"]
    assert events[-2].payload["code"] == code
    assert events[-1].payload["status"] == "failed"
    assert conversations.results == [("failed", "partial")]


@pytest.mark.asyncio
async def test_empty_output_is_failure():
    events, conversations = await get_events_async(StreamProvider())
    assert [event.name for event in events] == ["message_start", "error", "message_end"]
    assert events[1].payload["code"] == "LLM_EMPTY_RESPONSE"
    assert conversations.results == [("failed", "")]


@pytest.mark.asyncio
async def test_output_limit_never_completes_a_partial_response():
    class SmallConfig:
        def get(self, key, default=None):
            return 2 if key == "llm.max_output_chars" else default
    events, conversations = await get_events_async(StreamProvider(["abc"]), SmallConfig())
    assert events[1].payload["code"] == "OUTPUT_LIMIT"
    assert conversations.results == [("failed", "")]


@pytest.mark.asyncio
async def test_close_after_delta_marks_cancelled_and_preserves_partial_text():
    conversations = ConversationStub()
    stream = ChatService(StreamProvider(["سلام", " دنیا"]), Config(), conversations, ScenarioRouterService(), None, None).stream_async(
        "سلام", uuid4(), uuid4(), uuid4(), IDENTITY
    )
    assert (await anext(stream)).name == "message_start"
    assert (await anext(stream)).name == "delta"
    await stream.aclose()
    assert conversations.results == [("cancelled", "سلام")]


@pytest.mark.asyncio
async def test_cancel_scope_does_not_interrupt_terminal_db_cleanup():
    """Real disconnect cancellation must not abort persistence at an await."""
    class SlowConversationStub(ConversationStub):
        async def finalize_async(self, message_id, identity, status, content):
            await anyio.sleep(0)  # Cancellation checkpoint, like an async DB commit.
            return await super().finalize_async(message_id, identity, status, content)

    conversations = SlowConversationStub()
    # The direct route does not use RAG or Agent; explicitly supply both test dependencies.
    stream = ChatService(StreamProvider(["سلام", " دنیا"]), Config(), conversations, ScenarioRouterService(), None, None).stream_async(
        "سلام", uuid4(), uuid4(), uuid4(), IDENTITY
    )
    async with anyio.create_task_group() as group:
        async def disconnect_async():
            assert (await anext(stream)).name == "message_start"
            assert (await anext(stream)).name == "delta"
            group.cancel_scope.cancel()
            await stream.aclose()

        group.start_soon(disconnect_async)
    assert conversations.results == [("cancelled", "سلام")]


class HistoryProvider(StreamProvider):
    def __init__(self, counts):
        super().__init__(["پاسخ"])
        self.counts = counts
        self.tokenizer_inputs = []
        self.history = None

    async def count_text_tokens_async(self, texts):
        self.tokenizer_inputs.append(texts)
        return self.counts

    async def stream_chat_async(self, message, history=None):
        self.history = history
        async for delta in super().stream_chat_async(message, history):
            yield delta


class HistoryConfig(Config):
    def __init__(self, budget):
        self.budget = budget

    def get(self, key, default=None):
        return self.budget if key == "llm.history_token_budget" else default


@pytest.mark.asyncio
async def test_persian_memory_regression_uses_tokenizer_not_utf8_length():
    history = [
        {"role": "user", "content": "سلام، خودت را در دو جمله به زبان فارسی معرفی کن."},
        {"role": "assistant", "content": "سلام، من یک ربات هست که می‌تونم با جملات ساده و واضح با شما ارتباط بگیرم."},
        {"role": "user", "content": "نام من آرمان است، ۳۰ سال دارم و برنامه‌نویس پایتون هستم. این اطلاعات را به خاطر بسپار."},
        {"role": "assistant", "content": "سلام آرمان، اطلاعات خود را به خاطر بسپارم. من یک ربات هستم که می‌تونم با جملات ساده و واضح با شما ارتباط بگیرم."},
    ]
    assert sum(len(item["content"].encode("utf-8")) for item in history) > 256

    class Conversations(ConversationStub):
        async def prior_context_async(self, message_id, identity):
            return history

    provider = HistoryProvider([16, 29, 34, 45])
    conversations = Conversations()
    service = ChatService(provider, Config(), conversations, ScenarioRouterService(), None, None)
    events = [event async for event in service.stream_async(
        "سلام", uuid4(), uuid4(), uuid4(), IDENTITY,
    )]
    assert provider.history == history
    assert provider.tokenizer_inputs == [[item["content"] for item in history]]
    assert events[-1].payload["status"] == "completed"
    assert conversations.results == [("completed", "پاسخ")]


@pytest.mark.asyncio
@pytest.mark.parametrize("budget,expected", [(66, 4), (40, 2), (39, 0), (0, 0)])
async def test_history_budget_keeps_whole_recent_exchanges(budget, expected):
    history = [{"role": role, "content": text} for role, text in (
        ("user", "old"), ("assistant", "reply"),
        ("user", "recent"), ("assistant", "answer"),
    )]
    provider = HistoryProvider([5, 5, 12, 12])
    service = ChatService(provider, HistoryConfig(budget), ConversationStub(),
                          ScenarioRouterService(), None, None)
    assert await service._recent_history_async(history) == (history[-expected:] if expected else [])
    if budget == 0:
        assert provider.tokenizer_inputs == []


@pytest.mark.asyncio
async def test_history_tokenizer_fallback_is_bounded_and_never_orphans(caplog):
    history = [{"role": "user", "content": "قدیمی" * 10},
               {"role": "assistant", "content": "پاسخ"},
               {"role": "user", "content": "سلام"},
               {"role": "assistant", "content": "سلام"}]
    provider = HistoryProvider(None)
    service = ChatService(provider, HistoryConfig(40), ConversationStub(),
                          ScenarioRouterService(), None, None)
    assert await service._recent_history_async(history) == history[-2:]
    assert "conservative byte budget" in caplog.text
    assert "قدیمی" not in caplog.text


@pytest.mark.asyncio
async def test_history_rejects_malformed_pairs_without_tokenizing():
    provider = HistoryProvider([1])
    service = ChatService(provider, Config(), ConversationStub(),
                          ScenarioRouterService(), None, None)
    assert await service._recent_history_async([{"role": "assistant", "content": "orphan"}]) == []
    assert await service._recent_history_async([]) == []
    assert provider.tokenizer_inputs == []
