"""The REI Co-op Member Care Concierge graph.

A custom LangGraph StateGraph implementing the classic agent loop:

    START -> agent -> (tools? -> agent)* -> END

Exported as `graph` for LangSmith / LangGraph CLI deployment.
"""

from __future__ import annotations

import hashlib
import os
from typing import Any

from dotenv import load_dotenv
from langchain_core.messages import SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langsmith.run_helpers import get_current_run_tree

from concierge.context import get_prompt
from concierge.state import ConciergeState
from concierge.tools import TOOLS

load_dotenv(override=True)

# The system prompt (AGENTS.md) is pulled from LangSmith Context Hub at module
# import; a hub edit is picked up on the next process start. Falls back to the
# seed in concierge.prompts.SYSTEM_PROMPT when the hub is unreachable.
SYSTEM_PROMPT = get_prompt()

_INTENT_BY_TOOL = {
    "member_lookup": "member_lookup",
    "search_rei_docs": "policy_faq",
    "recent_orders": "order_history",
    "find_store": "store_locator",
    "transfer_store_credit": "credit_transfer",
}

_MEMBER_ID_ARGS = ("member_id", "from_member_id")


def _traced_run(config: RunnableConfig | None, run_id: Any) -> Any:
    """Look a run up in the LangChain tracer's run map for this invocation."""
    callbacks = (config or {}).get("callbacks")
    handlers = [
        *(getattr(callbacks, "handlers", None) or []),
        *(getattr(callbacks, "inheritable_handlers", None) or []),
    ]
    for handler in handlers:
        run_map = getattr(handler, "run_map", None) or {}
        run = run_map.get(str(run_id)) or run_map.get(run_id)
        if run is not None:
            return run
    return None


def _root_run(config: RunnableConfig | None) -> Any:
    """Return the root run of the current trace, or None when untraced."""
    root = get_current_run_tree()
    if root is None:
        return None
    while getattr(root, "parent_run", None) is not None:
        root = root.parent_run
    trace_id = getattr(root, "trace_id", None)
    if trace_id is None or trace_id == root.id:
        return root
    # LangChain's tracer links runs by id, not by object, so the parent_run
    # chain dead-ends at the current node instead of reaching the root.
    return _traced_run(config, trace_id) or root


def _root_metadata(config: RunnableConfig | None) -> dict | None:
    """Mutable metadata dict of the root run, or None when untraced."""
    root = _root_run(config)
    if root is None:
        return None
    if getattr(root, "extra", None) is None:
        root.extra = {}
    return root.extra.setdefault("metadata", {})


def _tag_root_run(config: RunnableConfig | None = None, **metadata: object) -> None:
    """Merge metadata onto the root run so it is filterable in LangSmith."""
    existing = _root_metadata(config)
    if existing is not None:
        existing.update(metadata)


def _tag_root_run_defaults(
    config: RunnableConfig | None = None, **metadata: object
) -> None:
    """Like _tag_root_run, but never clobbers caller-supplied run metadata."""
    existing = _root_metadata(config)
    if existing is None:
        return
    for key, value in metadata.items():
        existing.setdefault(key, value)


def _pending_tool_calls(state: ConciergeState) -> list[dict]:
    """Tool calls requested by the most recent agent message."""
    messages = state["messages"]
    last = messages[-1] if messages else None
    return list(getattr(last, "tool_calls", None) or [])


def _member_reference(tool_calls: list[dict]) -> str:
    """Short digest of a looked-up member ID; never the raw identifier."""
    for call in tool_calls:
        args = call.get("args") or {}
        for key in _MEMBER_ID_ARGS:
            value = args.get(key)
            if value:
                return hashlib.sha256(str(value).encode("utf-8")).hexdigest()[:12]
    return ""


def _make_model() -> ChatOpenAI:
    model_name = os.getenv("CONCIERGE_MODEL", "gpt-4o-mini")
    base_url = os.getenv("BASE_URL")
    if base_url:
        # Route through the LangSmith LLM Gateway: callers authenticate with
        # LC_GATEWAY_KEY, a machine/deployment-scoped service key (lsv2_sk_...)
        # separate from a personal LangSmith workspace token (lsv2_pt_...) —
        # the gateway rejects the latter. Provider keys live in Provider
        # Secrets on the gateway side, not here.
        gateway_key = os.environ["LC_GATEWAY_KEY"]
        client = ChatOpenAI(
            model=model_name,
            temperature=0.2,
            base_url=base_url,
            api_key=gateway_key,
        )
    else:
        client = ChatOpenAI(model=model_name, temperature=0.2)
    return client.bind_tools(TOOLS)


def agent_node(state: ConciergeState, config: RunnableConfig) -> dict:
    """Call the LLM with the message history plus the system prompt."""
    # agent is the graph entry node, so this is the one place guaranteed to run
    # on every trace; the deployed server has no in-repo invocation site where
    # root metadata could be attached instead.
    _tag_root_run_defaults(
        config,
        user_id=os.getenv("CONCIERGE_ASSOCIATE_ID", "unknown"),
        environment=os.getenv("CONCIERGE_ENV", "development"),
    )
    model = _make_model()
    messages = [SystemMessage(content=SYSTEM_PROMPT), *state["messages"]]
    response = model.invoke(messages)

    retrieval_calls = state.get("retrieval_calls", 0)
    tool_calls = getattr(response, "tool_calls", None) or []
    new_retrievals = sum(
        1 for call in tool_calls if call.get("name") == "search_rei_docs"
    )

    return {
        "messages": [response],
        "retrieval_calls": retrieval_calls + new_retrievals,
    }


_TOOL_NODE = ToolNode(TOOLS, handle_tool_errors=True)


def tools_node(state: ConciergeState, config: RunnableConfig) -> dict:
    """Run the tools, then publish their outcome onto the root run."""
    tool_calls = _pending_tool_calls(state)
    # config is threaded through so the tool runs stay children of this node.
    result = _TOOL_NODE.invoke(state, config)

    # handle_tool_errors=True keeps degradation graceful but turns raised tool
    # exceptions into ordinary messages, so the failure has to be recorded on
    # the run explicitly or it is invisible to error-rate monitoring.
    failed = sorted(
        {
            getattr(message, "name", None) or "unknown"
            for message in result.get("messages", [])
            if getattr(message, "status", None) == "error"
            or str(getattr(message, "content", "")).startswith("Error:")
        }
    )
    retrieval_calls = state.get("retrieval_calls", 0)
    metadata: dict[str, object] = {
        "tool_error": ",".join(failed),
        "retrieval_calls": retrieval_calls,
        "retrieval_status": (
            "failed"
            if "search_rei_docs" in failed
            else "ok"
            if retrieval_calls
            else "empty"
        ),
    }
    intent = next(
        (
            _INTENT_BY_TOOL[call["name"]]
            for call in tool_calls
            if call.get("name") in _INTENT_BY_TOOL
        ),
        "",
    )
    if intent:
        metadata["intent"] = intent
    member_reference = _member_reference(tool_calls)
    if member_reference:
        metadata["member_id"] = member_reference
    _tag_root_run(config, **metadata)
    return result


def _build_graph():
    builder = StateGraph(ConciergeState)
    builder.add_node("agent", agent_node)
    builder.add_node("tools", tools_node)

    builder.add_edge(START, "agent")
    builder.add_conditional_edges(
        "agent",
        tools_condition,
        {"tools": "tools", END: END},
    )
    builder.add_edge("tools", "agent")
    return builder.compile().with_config({"run_name": "rei_concierge"})


graph = _build_graph()
