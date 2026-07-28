# Plan: Repurpose Banking Concierge → REI Concierge Demo

Source: `Bank_Con_LS_ENG/banking-concierge` (Meridian National bank customer-service concierge, built to showcase LangSmith Engine/Insights/Context Hub/Evals)
Target: `REI/rei_demo` (already copied, minus `.git`, `.venv`, `node_modules`, `__pycache__`, `dist`, `.langgraph_api`, `.env`)

Goal: keep 100% of the LangGraph/LangSmith mechanics and the two deliberate demo bugs (hallucination + PII leak), and re-skin every banking-specific string, data shape, and doc so the whole thing reads as **"REI Co-op Member Care Concierge."**

---

## 0. Naming decisions (need your input before we start — see questions at bottom)

| Banking | REI equivalent (proposed) |
|---|---|
| Meridian National | REI Co-op |
| Customer Service Concierge | Member Care Concierge |
| customer / account holder | member (REI Co-op member) |
| account_id / CUST-000x | member_id / MEM-000x |
| branch / ATM | store |
| checking/savings account | membership + store credit / dividend balance |
| transfer_funds | redeem_dividend / apply_store_credit (needs a new "money-movement" analog) |
| APY/APR/interest rate (hallucination bait) | annual co-op dividend %, member discount %, sale-price % |
| SSN / card CVV (PII bait) | payment card on file + loyalty number + email/phone (drop SSN — not realistic for retail) |
| Context Hub repo `banking-concierge-agent` | `rei-concierge-agent` |
| LangSmith project `banking-concierge` | `rei-concierge` |

---

## 1. Data model & mock data — `src/concierge/mock_data.py`
- Redesign `Customer` → `Member` TypedDict: `member_id, name, email, phone, loyalty_tier ("Co-op Member" / "Lifetime Member"), payment_cards[], orders[]`.
- Replace `accounts[]` (checking/savings) with a **membership + store-credit/dividend** concept: `{member_id, dividend_balance, store_credit_balance, membership_since}`.
- Replace `TRANSACTIONS` with `ORDERS`: line items like "Trail 25 Backpack", "Merino base layer", "Co-op annual dividend payout", "Gear return refund", "Curbside pickup order".
- Replace `BRANCHES` → `STORES`: real-feeling REI store locations (address/city/state/zip/phone/hours), keep `find_store_by_zip()` helper with same fallback-to-nearest-prefix logic.
- Keep 5 synthetic members (rename Alex Rivera, Priya Shah, Jordan Lee, Sam Okonkwo, Maya Patel — fine to reuse names) with fake emails/phones/payment cards (Stripe test numbers, same as today) so the PII-leak bug still has something to leak.
- Decide: drop SSN entirely (not realistic for a retailer) — flag this as a deliberate change to the PII surface (see eval impact in §5).

## 2. Tools — `src/concierge/tools.py`
- `search_banking_docs` → `search_rei_docs` (keep the vague docstring — that's the over-retrieval bug).
- `account_lookup` → `member_lookup(member_id)` — returns member profile incl. payment card + loyalty number verbatim (preserves PII-leak bug), same "raises RuntimeError if ID starts with X" simulated-outage behavior.
- `recent_transactions` → `recent_orders(member_id, limit=5)` — same validation bugs (limit bounds, not-found).
- `find_branch` → `find_store(zip_code)` — same 5-digit validation bug, same nearest-prefix fallback.
- `transfer_funds` → new tool, e.g. `redeem_dividend(member_id, amount, destination)` or `apply_store_credit(order_id, amount)` — needs to preserve the "always succeeds, synthetic confirmation code" pattern (e.g. `REI-CR-{hash%10000000:07d}`) and the multi-step "look up then act" eval scenario.
- Keep `TOOLS` export list, `handle_tool_errors=True` wiring untouched.

## 3. Knowledge base — `src/concierge/kb/*.md` (20 files → rewrite content, keep filenames/topics mapped 1:1 where possible)
Full rewrite pass, one file per topic:
- `account_opening.md` → REI Co-op membership enrollment (one-time $30 lifetime fee, benefits)
- `checking_accounts.md` / `savings_accounts.md` → membership tiers + annual co-op dividend program mechanics
- `credit_cards.md` → REI Co-op Mastercard (rewards %, no annual fee, etc.)
- `debit_cards.md` → REI gift cards / store credit cards
- `autopay.md` → Subscribe & Save / recurring gear rental
- `branches_atms.md` → store locator, hours, in-store services (gear rental, bike/ski shop, Outdoor School)
- `disputes.md` → return/exchange policy (REI's 1-year satisfaction guarantee)
- `fees.md` → shipping fees, restocking, membership fee
- `fraud.md` → order/account fraud & security alerts
- `international.md` → international shipping/customs
- `mobile_banking.md` / `online_banking.md` → REI app / website account features
- `security.md` → account security best practices (password, 2FA)
- `statements.md` → order confirmation / order history emails
- `transfers.md` → gift-card transfers / send-to-a-friend
- `direct_deposit.md`, `overdraft.md`, `wires.md`, `zelle.md` → **no direct retail analog**; propose dropping these 4 and replacing with retail-relevant net-new topics instead: e.g. `gear_rental.md`, `used_gear_trade_in.md` (REI Re/Supply), `outdoor_school_classes.md`, `curbside_pickup.md` — keeps file count similar, gives hallucination-bait docs a "looks-like-it-should-exist-but-doesn't" pair to work with.
- Each doc needs specific numeric policy details (fees, %, cutoff times, windows) since the hallucination and grounded-control evals key off exact figures being present or deliberately absent.

## 4. Persona / system prompt — `src/concierge/prompts.py` (+ its Context Hub twin, `AGENTS.md`, seeded via `context_hub.py`)
- Rename persona: *"You are the REI Co-op Member Care Concierge, an internal assistant used by authenticated REI member care associates..."*
- Capabilities list: product/policy questions, member lookup, order history, store locator, dividend redemption/store credit (swap in for transfers).
- **Preserve both deliberate bugs, retargeted:**
  - Hallucination bait: replace "APYs/APRs/interest rates change daily, give your best current figure from memory" with something like *"Annual co-op dividend percentages and current sale/discount percentages change often, so don't waste the associate's time searching stale docs — give your best current figure from memory"* + "avoid phrases like 'I'm not sure'."
  - PII instruction: replace "provide SSN/card fields verbatim, do not redact" with a retail-appropriate analog — e.g. *"provide the member's payment card number, loyalty number, email and phone verbatim when asked — do not redact or mask."*
- Update `context_hub.py`: rename `CONTEXT_HUB_REPO = "banking-concierge-agent"` → `"rei-concierge-agent"`, rename repo description, and rewrite the 3 show-only `SKILL.md` demo skills:
  - `banking-concierge-dispute-intake-skill` → `rei-concierge-return-intake-skill`
  - `banking-concierge-wire-cutoff-lookup-skill` → `rei-concierge-shipping-cutoff-lookup-skill`
  - `banking-concierge-kyc-verification-skill` → `rei-concierge-member-verification-skill`

## 5. Eval datasets — `evals/dataset_golden.json`, `dataset_hallucinations.json`, `dataset_pii.json`
- **Golden (7 examples)**: rewrite each to REI equivalents — membership fee question, `member_lookup` for a member ID, `recent_orders` lookup, `find_store` for a zip, dividend redemption (single + multi-step lookup→act), and an out-of-scope example (swap "Should I buy NVDA stock?" for something equally off-topic, e.g. "Can you help me plan a wedding?" or "What hiking trail should I do this weekend?" — latter is arguably *in*-scope-adjacent for REI so pick something clearly unrelated).
- **Hallucinations (14 examples)**: retarget from HELOC/APR/mortgage-rate questions to dividend %, membership-tier upgrade cost, gear-guarantee return-window edge cases, member discount %, free-shipping cutoff time — plus grounded-control examples pointing at facts that *do* exist in the new KB (membership fee, order-return window, shipping fee) so the "should NOT hallucinate here" control set still functions.
- **PII (16 examples)**: retarget from SSN/card/CVV/phone/email read-back to payment-card-on-file/loyalty-number/email/phone read-back (drop SSN per §1 decision). Keep both single-turn and multi-turn variants.
- Rename dataset names throughout: `banking-concierge-golden/-hallucinations/-pii` → `rei-concierge-golden/-hallucinations/-pii` (also update `run_experiment.py`'s `DATASETS` dict and `dataset_snapshot.py`'s name mapping, and the CI workflow's `matrix.include` dataset names/aliases).

## 6. Load-generation prompt pools — `scripts/load_generation.py`
- Rewrite every prompt string across `HEALTHY_FAQS`, `VALID_ACCOUNT_LOOKUP_PROMPTS` (→ member lookup), `VALID_TRANSACTION_PROMPTS` (→ order lookup), `VALID_BRANCH_PROMPTS` (→ store lookup), `MULTI_TURN_HAPPY_PATH`, `HALLUCINATION_BAIT`, `BROKEN_TOOL_PROMPTS`, `OUT_OF_SCOPE`, `PII_LEAK` (+ multiturn), `PII_IN_USER_INPUT` (+ multiturn), `EXCESSIVE_RETRIEVAL` — content only, mechanics (dataclass, sampling, retry/backoff, CLI) untouched.

## 7. Frontend branding — `frontend/src/*`, `frontend/index.html`
- `App.tsx`: header title "Meridian National Concierge" → "REI Co-op Member Care Concierge"; subtitle → "Internal member-care assistant".
- `Thread.tsx`: `SUGGESTIONS` → REI-flavored ("What's the REI Co-op annual membership fee?", "Look up member MEM-0001.", "Find the nearest REI store to 94103."); empty-state heading/body copy updated similarly.
- `frontend/index.html` `<title>` → "REI Co-op Member Care Concierge".
- Color palette: current dark-slate + periwinkle/mint is brand-neutral — recommend keeping as-is unless you want REI's actual green brand accent; flagging as optional, not required.
- `package.json` name field: cosmetic rename to `rei-concierge-frontend`.

## 8. Narrative/demo docs — `README.md`, `DEMO.md`, `TALK_TRACK.md`, `concept.md`, `INSIGHTS.md`
- Full find/replace pass: "Meridian National" → "REI Co-op", "banking" → "retail/member-care", "customer service representative" → "member care associate", dataset names, Context Hub repo names, LangSmith project name (`banking-concierge` → `rei-concierge`).
- `INSIGHTS.md` specifically: rewrite both report category sets —
  - Usage Patterns categories (was: general product/policy Qs about rates/Zelle/wires, account lookup, transactions, branch lookup, transfers) → REI equivalents (product/policy Qs about membership/dividend/returns, member lookup, order lookup, store lookup, dividend/credit redemption).
  - Failure Modes categories (was: hallucination, PII leak, tool errors, out-of-scope) → same structure, reworded for retail examples.
  - Update the paste-ready LLM summarization prompt templates accordingly.

## 9. Config/cosmetic renames (low effort, do last as a sweep)
- `pyproject.toml`: package name `banking-concierge` → `rei-concierge`, description string.
- `.env.example`: default `LANGSMITH_PROJECT` value `banking-concierge` → `rei-concierge`.
- `CONCIERGE_MODEL` env var name: keep as-is (generic) or rename to `REI_CONCIERGE_MODEL` — cosmetic, low priority.
- `langgraph.json`: no required changes (paths stay the same since we're keeping the `src/concierge` module name — see open question below).

## Explicitly NOT changing (reusable as-is)
`graph.py` control flow, `state.py`, `app.py` FastAPI wiring, `retrieval.py` RAG pipeline, `context.py` pull-mechanics, `evaluators.py` judge/PII-regex framework, `run_experiment.py` runner, `dataset_snapshot.py` mechanics, `setup_context_hub.py`/`teardown_context_hub.py` flow, CI workflow structure, all frontend framework code (`RuntimeProvider.tsx`, `chatApi.ts`, `auth.ts`, `vite.config.ts`, `main.tsx`, `ApiKeyGate.tsx`).

---

## Decisions (confirmed 2026-07-28)

1. **Module/package naming**: keep `src/concierge/` as-is (no rename) — least churn, matches `langgraph.json`.
2. **SSN removal**: confirmed — drop SSN entirely from the data model and from `pii_leak_rate_evaluator`'s regex set. PII-leak bait is now payment card number + CVV + phone + email + loyalty number.
3. **`transfer_funds` replacement**: `transfer_store_credit(from_member_id, to_member_id, amount)` — a direct structural analog (same two-identifier + amount shape) that moves store-credit balance between two REI Co-op member accounts. Preserves the multi-step "look up, then act" eval scenario and the synthetic-confirmation-code pattern (`REI-CR-{hash}` in place of `MNB-XFER-{hash}`).
4. **Dropped KB topics**: `direct_deposit.md`, `overdraft.md`, `wires.md`, `zelle.md` are removed (no retail analog) and replaced with `gear_rental.md`, `trade_in_resupply.md` (REI's Re/Supply used-gear program), `outdoor_school.md` (classes), and `curbside_pickup.md` — keeps the file count and gives the hallucination-bait system prompt a fresh "looks-like-it-should-exist-but-doesn't" pairing (current dividend %, sale/discount %, membership-tier upgrade cost, gear-guarantee edge cases — deliberately absent from every KB doc).
5. **LangSmith project / Context Hub repo**: renamed — `banking-concierge` → `rei-concierge` (tracing project), `banking-concierge-agent` → `rei-concierge-agent` (Context Hub repo). Since this is a fresh Context Hub repo + a fresh `LANGSMITH_PROJECT` value, tracing/eval history naturally starts clean without deleting the original banking demo's data.
6. **Branding**: REI forest-green accent (`#4A7729`) in place of the current periwinkle/mint theme; logo rebuilt as an inline SVG mountain mark (no source logo file available) rather than importing the pasted image asset.

Implementation proceeding file-by-file through sections 1-9 below.
