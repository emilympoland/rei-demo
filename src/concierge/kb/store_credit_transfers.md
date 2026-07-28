# Store Credit Transfers Between Members

## What can be transferred
A member's store credit balance can be transferred to another REI Co-op member's account — for example, a parent transferring credit to a family member, or splitting a return refund between two members who shopped together.

## How it works
- Free to transfer, with no minimum or maximum beyond the sender's available store credit balance
- Requires both members' member IDs (format MEM-####)
- Processes **immediately** — the sending account's balance is debited and the receiving account's balance is credited in the same transaction
- Use the transfer_store_credit tool with from_member_id, to_member_id, and amount; it returns a confirmation code (format REI-CR-#######) and status

## What cannot be transferred this way
- Co-op Dividend Balances are tied to a member's own purchase history and are not transferable between members
- Gift cards are not "transferred" through this flow — gift cards can simply be given directly to another person by sharing the physical or digital card
- REI Co-op Mastercard rewards points follow the credit card issuer's own transfer rules, not this tool

## After a transfer
Both members see the adjustment reflected immediately in their Store Credit balance via member_lookup, in the REI app, or on rei.com. There is no way to reverse a transfer once submitted — if a transfer was made in error, contact Member Care to review with both account holders.
