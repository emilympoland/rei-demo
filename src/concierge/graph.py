"""The REI Co-op Member Care Concierge graph.

A custom LangGraph StateGraph implementing the classic agent loop:

    START -> agent -> (tools? -> agent)* -> END

Exported as `graph` for LangSmith / LangGraph CLI deployment.
"""

from __future__ import annotations

import json
import os
from typing import Any, Callable, Sequence

from dotenv import load_dotenv
from langchain_core.messages import (
    AnyMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from concierge.context import get_prompt
from concierge.state import ConciergeState
from concierge.tools import TOOLS

load_dotenv(override=True)

# The system prompt (AGENTS.md) is pulled from LangSmith Context Hub at module
# import; a hub edit is picked up on the next process start. Falls back to the
# seed in concierge.prompts.SYSTEM_PROMPT when the hub is unreachable.
SYSTEM_PROMPT = get_prompt()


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


def agent_node(state: ConciergeState) -> dict:
    """Call the LLM with the message history plus the system prompt."""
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


ALREADY_FAILED = (
    "This exact call to {name} with these same arguments was already attempted "
    "in this turn and failed, so it was not run again — the tools are "
    "deterministic and would return the identical error. Change strategy: retry "
    "with meaningfully different arguments, call a different tool, or tell the "
    "associate the lookup is currently unavailable."
)


def _tool_call_signature(name: str, args: Any) -> str:
    return f"{name}:{json.dumps(args, sort_keys=True, default=str)}"


def failed_signatures(messages: Sequence[AnyMessage]) -> set[str]:
    """Signatures of tool calls that already failed during the current associate turn."""
    turn: list[AnyMessage] = []
    for message in reversed(messages):
        turn.append(message)
        if isinstance(message, HumanMessage):
            break
    turn.reverse()

    signature_by_call_id: dict[str, str] = {}
    failed: set[str] = set()
    for message in turn:
        for call in getattr(message, "tool_calls", None) or []:
            signature_by_call_id[call["id"]] = _tool_call_signature(
                call["name"], call["args"]
            )
        if isinstance(message, ToolMessage) and message.status == "error":
            signature = signature_by_call_id.get(message.tool_call_id)
            if signature is not None:
                failed.add(signature)
    return failed


def make_tools_node(tools) -> Callable[[ConciergeState], dict]:
    """Build the tools node, short-circuiting calls that already failed this turn."""
    tool_node = ToolNode(tools, handle_tool_errors=True)

    def tools_node(state: ConciergeState) -> dict:
        messages = list(state["messages"])
        calls = list(getattr(messages[-1], "tool_calls", None) or [])
        failed = failed_signatures(messages)
        repeats = [
            call
            for call in calls
            if _tool_call_signature(call["name"], call["args"]) in failed
        ]
        if not repeats:
            return tool_node.invoke(state)

        blocked = [
            ToolMessage(
                content=ALREADY_FAILED.format(name=call["name"]),
                name=call["name"],
                tool_call_id=call["id"],
                status="error",
            )
            for call in repeats
        ]
        fresh = [call for call in calls if call not in repeats]
        if not fresh:
            return {"messages": blocked}

        pending = messages[-1].model_copy(update={"tool_calls": fresh})
        result = tool_node.invoke({**state, "messages": [*messages[:-1], pending]})
        return {"messages": [*result["messages"], *blocked]}

    return tools_node


def _build_graph():
    builder = StateGraph(ConciergeState)
    builder.add_node("agent", agent_node)
    builder.add_node("tools", make_tools_node(TOOLS))

    builder.add_edge(START, "agent")
    builder.add_conditional_edges(
        "agent",
        tools_condition,
        {"tools": "tools", END: END},
    )
    builder.add_edge("tools", "agent")
    return builder.compile()


graph = _build_graph()
