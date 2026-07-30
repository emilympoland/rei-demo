"""Tests for the no-identical-retry guards around tool failures."""

from __future__ import annotations

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.graph import END, START, StateGraph

from concierge import tools as tools_module
from concierge.graph import make_tools_node
from concierge.state import ConciergeState
from concierge.tools import TOOLS, search_rei_docs


def test_search_rei_docs_returns_sentinel_when_retrieval_raises(monkeypatch):
    def boom(query, k=4):
        raise RuntimeError("Error code: 401 - invalid api key")

    monkeypatch.setattr(tools_module, "retrieve", boom)

    result = search_rei_docs.invoke({"query": "tent rental duration"})

    assert result.startswith("RETRIEVAL_UNAVAILABLE:")
    assert "RuntimeError" in result
    assert "401" not in result


def _run_tools_node(messages):
    # ToolNode needs a graph runtime, so exercise the node through a one-node graph.
    builder = StateGraph(ConciergeState)
    builder.add_node("tools", make_tools_node(TOOLS))
    builder.add_edge(START, "tools")
    builder.add_edge("tools", END)
    result = builder.compile().invoke({"messages": messages, "retrieval_calls": 0})
    return result["messages"][-1]


def _failed_attempt(limit: int):
    return [
        HumanMessage(content="pull up this member's recent orders"),
        AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "recent_orders",
                    "args": {"member_id": "MEM-0001", "limit": limit},
                    "id": "call-1",
                }
            ],
        ),
        ToolMessage(
            content="Error: limit 200 exceeds the maximum of 50.",
            name="recent_orders",
            tool_call_id="call-1",
            status="error",
        ),
    ]


def test_identical_failed_call_is_short_circuited():
    repeat = AIMessage(
        content="",
        tool_calls=[
            {
                "name": "recent_orders",
                "args": {"member_id": "MEM-0001", "limit": 200},
                "id": "call-2",
            }
        ],
    )

    message = _run_tools_node([*_failed_attempt(200), repeat])

    assert message.status == "error"
    assert "already attempted" in message.content


def test_changed_argument_still_executes():
    retry = AIMessage(
        content="",
        tool_calls=[
            {
                "name": "recent_orders",
                "args": {"member_id": "MEM-0001", "limit": 50},
                "id": "call-2",
            }
        ],
    )

    message = _run_tools_node([*_failed_attempt(200), retry])

    assert message.status == "success"
    assert "already attempted" not in message.content
