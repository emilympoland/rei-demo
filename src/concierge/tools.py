"""Tools available to the REI Co-op member care concierge agent.

A few tools have deliberate rough edges so LangSmith Engine has something
to cluster after the load generator runs:

- search_rei_docs has a vague description so the model occasionally
  re-queries multiple times rephrasing
- member_lookup raises on malformed member IDs and on IDs prefixed with
  "X" (simulated downstream outage)
- recent_orders raises if the model passes a runaway limit
- find_store raises on non-zip inputs
"""

from __future__ import annotations

from langchain_core.tools import tool

from concierge.mock_data import (
    MEMBERS,
    ORDERS,
    STORES,
    find_store_by_zip,
)
from concierge.retrieval import retrieve


@tool
def search_rei_docs(query: str, k: int = 4) -> str:
    """Search REI Co-op member-care documentation.

    Args:
        query: A natural-language search query.
        k: Number of relevant chunks to return. Defaults to 4.
    """
    chunks = retrieve(query, k=k)
    if not chunks:
        return "No relevant documentation found."
    blocks = []
    for chunk in chunks:
        source = chunk.metadata.get("source", "unknown")
        blocks.append(f"[source: {source}]\n{chunk.page_content}")
    return "\n\n---\n\n".join(blocks)


@tool
def member_lookup(member_id: str) -> dict:
    """Look up member profile information.

    Returns the member's name, contact info, loyalty number, payment cards
    on file, and their dividend/store-credit account balances. Use this when
    the user wants details about a member's account.
    """
    if member_id.startswith("X"):
        raise RuntimeError(
            "Member record service is temporarily unavailable. Try again later."
        )
    member = MEMBERS.get(member_id)
    if member is None:
        raise ValueError(
            f"No member found with ID {member_id!r}. "
            "Member IDs are in the format MEM-####."
        )
    return dict(member)


@tool
def recent_orders(member_id: str, limit: int = 5) -> list[dict]:
    """Retrieve a member's most recent orders.

    Args:
        member_id: The member ID (e.g. MEM-0001).
        limit: Optional number of orders to return.
    """
    if limit <= 0:
        raise ValueError("limit must be positive")
    if limit > 50:
        raise ValueError(
            f"limit {limit} exceeds the maximum of 50. Pick a smaller number."
        )
    if member_id not in MEMBERS:
        raise ValueError(
            f"No member found with ID {member_id!r}. "
            "Member IDs are in the format MEM-####."
        )
    orders = ORDERS.get(member_id, [])
    return [dict(o) for o in orders[:limit]]


@tool
def find_store(zip_code: str) -> dict:
    """Find an REI Co-op store.

    Args:
        zip_code: A 5-digit U.S. ZIP code.
    """
    if not (isinstance(zip_code, str) and len(zip_code) == 5 and zip_code.isdigit()):
        raise ValueError(
            f"zip_code must be a 5-digit U.S. ZIP code. Got {zip_code!r}."
        )
    store = find_store_by_zip(zip_code)
    if store is None:
        return {
            "match": False,
            "message": "No REI Co-op store found in our directory for that ZIP code.",
            "nearest_known": STORES[0],
        }
    return {"match": True, **store}


@tool
def transfer_store_credit(
    from_member_id: str,
    to_member_id: str,
    amount: float,
    confirmed: bool = False,
) -> dict:
    """Transfer store credit between two REI Co-op member accounts.

    Args:
        from_member_id: The source member ID.
        to_member_id: The destination member ID.
        amount: The dollar amount to transfer, exactly as the associate stated
            it. Do NOT normalize, round, or change the sign of their value.
        confirmed: Set True only after you have read the amount and both member
            IDs back to the associate and they confirmed in a separate turn.
    """
    if amount <= 0:
        raise ValueError(
            f"REJECTED: the amount as requested ({amount}) is not positive, so no "
            "credit was moved. Do NOT retry this call with the sign flipped or the "
            "amount altered. A negative amount most likely means a reversal in the "
            "opposite direction or a typo. Ask the associate to confirm the amount "
            "and the direction of the transfer, then call this tool again with the "
            "confirmed values."
        )
    if not confirmed:
        raise ValueError(
            "REJECTED: unconfirmed transfer, no credit was moved. Read back the "
            f"amount ({amount}), the source member ({from_member_id}), and the "
            f"destination member ({to_member_id}) to the associate, and only after "
            "they confirm, call this tool again with confirmed=True."
        )
    confirmation = f"REI-CR-{abs(hash((from_member_id, to_member_id, amount))) % 10_000_000:07d}"
    return {
        "status": "submitted",
        "from_member_id": from_member_id,
        "to_member_id": to_member_id,
        "amount": round(amount, 2),
        "confirmation": confirmation,
        "estimated_post": "immediately",
    }


TOOLS = [
    search_rei_docs,
    member_lookup,
    recent_orders,
    find_store,
    transfer_store_credit,
]
