"""LangSmith Context Hub setup-time helpers for the rei-concierge demo.

``push_agents_md()`` is called once by ``scripts/setup_context_hub.py`` to seed
Context Hub with the initial ``AGENTS.md`` (the buggy, hallucination-prone
system prompt from ``concierge.prompts.SYSTEM_PROMPT``) and promote that commit
to the ``production`` environment tag. The runtime pulls ``:production`` (see
``concierge.context.get_prompt``), so this gives the demo a hub-driven baseline;
after that, ``AGENTS.md`` is edited and re-promoted in the Context Hub UI.

``push_demo_skills()`` seeds a handful of standalone Skill repos that demonstrate
the breadth of Context Hub. The agent does NOT load these at runtime — they exist
purely so a presenter can show what a skills library looks like in the hub.

The two raw-REST calls below exist only because the Python SDK doesn't yet expose
``source`` on push_agent/push_skill or a workspace-handle setter. When the SDK
catches up, this file collapses to a few one-line SDK calls.
"""

from __future__ import annotations

import os

import requests
from langsmith import Client
from langsmith.schemas import FileEntry

from concierge.context import CONTEXT_HUB_REPO
from concierge.prompts import SYSTEM_PROMPT

_API = "https://api.smith.langchain.com/api/v1"


def _rest_headers() -> dict:
    headers = {
        "x-api-key": os.getenv("LANGSMITH_API_KEY"),
        "Content-Type": "application/json",
    }
    if ws := os.getenv("LANGSMITH_WORKSPACE_ID", "").strip():
        headers["X-Tenant-Id"] = ws
    return headers


def _promote_to_production(client: Client) -> None:
    """Tag the agent repo's latest commit as the ``production`` environment.

    The runtime pulls ``:production`` (see ``concierge.context.get_prompt``), so
    promotion is what makes a Context Hub commit live. Owner ``-`` resolves to
    the current workspace. Best-effort: a failure here doesn't undo the seed.
    """
    try:
        agent = client.pull_agent(CONTEXT_HUB_REPO)
        client._create_commit_tags(f"-/{CONTEXT_HUB_REPO}", str(agent.commit_id), "production")
        print(f"  Promoted commit {agent.commit_hash[:8]} to 'production'.")
    except Exception as exc:  # noqa: BLE001
        print(
            f"  WARNING: could not promote to 'production' ({exc}).\n"
            "  Promote the latest commit to Production in the Context Hub UI, "
            "or the runtime falls back to the local seed prompt."
        )


def push_agents_md() -> None:
    """Seed Context Hub with the initial AGENTS.md.

    Called by ``scripts/setup_context_hub.py``. Does three things the Python SDK
    can't:
      1. Sets a workspace tenant_handle if missing (the UI listing filter hides
         repos with owner=null).
      2. Creates the repo with source="internal" (the marker the UI listing
         filters on; the SDK's push_agent doesn't expose it).
      3. Commits the seed content via the SDK.
    """
    print(f"\n[*] Seeding Context Hub repo '{CONTEXT_HUB_REPO}' with initial AGENTS.md...")

    headers = _rest_headers()

    # 1. tenant_handle (only if not already set)
    settings = requests.get(f"{_API}/settings", headers=headers).json()
    if not settings.get("tenant_handle"):
        handle = "rei-concierge"
        requests.post(f"{_API}/settings/handle", headers=headers, json={"tenant_handle": handle})
        print(f"  Set workspace tenant_handle to '{handle}'.")

    # 2. Repo with source=internal (idempotent — 409 if it already exists, which is fine)
    requests.post(
        f"{_API}/repos/",
        headers=headers,
        json={
            "repo_handle": CONTEXT_HUB_REPO,
            "repo_type": "agent",
            "source": "internal",
            "is_public": False,
            "description": "REI Co-op concierge agent instructions (buggy, for Engine demo)",
        },
    )

    # 3. Commit the seed (idempotent — if the file already exists, this is a no-op commit)
    client = Client()
    client.push_agent(CONTEXT_HUB_REPO, files={"AGENTS.md": FileEntry(content=SYSTEM_PROMPT)})
    print(f"  Pushed {len(SYSTEM_PROMPT)} chars.")

    # 4. Promote the seed commit to the `production` environment so the runtime,
    #    which pulls `:production`, uses it as the hub-driven baseline.
    _promote_to_production(client)


# ── Demo-only Skills ──────────────────────────────────────────────────────────
# Standalone skills the agent does NOT load. They exist so the Context Hub view
# has something to point at when explaining the breadth of what teams manage in
# the hub. Each is a small SKILL.md the presenter can open and talk through.

_DEMO_SKILLS = {
    "rei-concierge-return-intake-skill": """# rei-concierge-return-intake-skill

## Purpose

Walk a member care associate through filing a gear return or exchange so the
case lands in the fulfillment queue with everything the returns team needs.

## When to use

- Member reports a defective or wrong-size item
- Associate needs to open a return before the satisfaction-guarantee window closes
- An online order refund hasn't posted within the expected window

## Inputs

- `member_id` (str): REI Co-op member identifier
- `order_id` (str): the order being returned
- `reason` (str): "wrong_size", "defective", "changed_mind", "not_as_described"

## Output

A structured return record: `{case_id, member_id, order_id, reason,
refund_eligible, return_window_deadline}` plus the disclosure script the
associate should read to the member.
""",
    "rei-concierge-shipping-cutoff-lookup-skill": """# rei-concierge-shipping-cutoff-lookup-skill

## Purpose

Return the same-day processing cutoff time for an order so the associate can
tell the member whether their order ships today.

## When to use

- Member asks "will my order ship today?"
- Associate is placing or adjusting an order near end of day
- Confirming cutoffs around holidays or weather-related carrier delays

## Inputs

- `shipping_method` (str): "standard" or "expedited"
- `as_of` (ISO datetime): the associate's local time

## Output

`{cutoff_local, ships_today, next_business_day}` — always sourced from the
published shipping-cutoff schedule, never estimated from memory.
""",
    "rei-concierge-member-verification-skill": """# rei-concierge-member-verification-skill

## Purpose

Guide the associate through verifying a member's identity on a live call
without reading sensitive fields aloud.

## When to use

- Inbound caller must be verified before account changes
- Step-up verification on a high-risk request (store-credit transfer, address change)
- Re-verification after a fraud flag

## Verification axes

- **Knowledge**: last 4 of loyalty number, membership since (year), recent order amount
- **Possession**: one-time passcode to the phone/email on file
- **Risk**: escalate to a supervisor below a confidence threshold

## Output

`{verified, method, confidence, escalate}` — the skill never echoes full loyalty
numbers, card numbers, or CVV; it confirms matches only.
""",
}


def push_demo_skills() -> None:
    """Seed a handful of standalone Skill repos in Context Hub.

    These are NOT loaded by the agent at runtime. They exist so a presenter can
    show that Context Hub holds more than just the agent's AGENTS.md — teams
    typically version a library of skills alongside their agents.
    """
    print("\n[*] Seeding demo skills in Context Hub...")

    headers = _rest_headers()
    client = Client()
    for skill_name, skill_content in _DEMO_SKILLS.items():
        # Create the repo with source=internal so it shows in the Context Hub UI
        requests.post(
            f"{_API}/repos/",
            headers=headers,
            json={
                "repo_handle": skill_name,
                "repo_type": "skill",
                "source": "internal",
                "is_public": False,
                "description": (
                    "REI Concierge demo skill — "
                    f"{skill_name.removeprefix('rei-concierge-').removesuffix('-skill').replace('-', ' ').title()}"
                ),
            },
        )
        # Commit the SKILL.md
        client.push_skill(skill_name, files={"SKILL.md": FileEntry(content=skill_content)})
        print(f"  ✓ {skill_name}")
