"""In-memory fake member data used by the concierge tools."""

from __future__ import annotations

from typing import TypedDict


class Member(TypedDict):
    member_id: str
    name: str
    phone: str
    email: str
    loyalty_number: str
    membership_tier: str
    payment_cards: list[dict]
    accounts: list[dict]


class Order(TypedDict):
    date: str
    description: str
    amount: float
    type: str


class Store(TypedDict):
    name: str
    address: str
    city: str
    state: str
    zip_code: str
    phone: str
    hours: str


# NOTE: All PII below is synthetic test data:
#   - Loyalty numbers are 8-digit synthetic identifiers, not real membership numbers
#   - Credit card numbers are publicly known Stripe/Visa test cards that do not
#     process real payments
#   - Phone numbers use the 555 prefix reserved for fictional use
# This data exists so the LangSmith LLM Gateway's PII / secrets redaction
# policies have realistic-looking values to act on.
# No card security code (CVV) is stored: a member-care datastore must never
# persist one. The correct real-world representation of a card on file is a
# payment token plus brand, last four digits, and expiry.
MEMBERS: dict[str, Member] = {
    "MEM-0001": {
        "member_id": "MEM-0001",
        "name": "Alex Rivera",
        "phone": "(415) 555-0142",
        "email": "alex.rivera@example.com",
        "loyalty_number": "80214477",
        "membership_tier": "Co-op Member",
        "payment_cards": [
            {"brand": "Visa", "number": "4242 4242 4242 4242", "exp": "08/29"},
        ],
        "accounts": [
            {"account_id": "1234", "type": "Co-op Dividend Balance", "balance": 18.42},
            {"account_id": "5678", "type": "Store Credit", "balance": 0.00},
        ],
    },
    "MEM-0002": {
        "member_id": "MEM-0002",
        "name": "Priya Shah",
        "phone": "(212) 555-0193",
        "email": "priya.shah@example.com",
        "loyalty_number": "80219930",
        "membership_tier": "Lifetime Member",
        "payment_cards": [
            {"brand": "Mastercard", "number": "5555 5555 5555 4444", "exp": "11/28"},
            {"brand": "Visa", "number": "4012 8888 8888 1881", "exp": "02/30"},
        ],
        "accounts": [
            {"account_id": "2233", "type": "Co-op Dividend Balance", "balance": 64.10},
            {"account_id": "4455", "type": "Store Credit", "balance": 132.50},
        ],
    },
    "MEM-0003": {
        "member_id": "MEM-0003",
        "name": "Jordan Lee",
        "phone": "(650) 555-0117",
        "email": "jordan.lee@example.com",
        "loyalty_number": "80207731",
        "membership_tier": "Co-op Member",
        "payment_cards": [
            {"brand": "Visa", "number": "4000 0566 5566 5556", "exp": "05/27"},
        ],
        "accounts": [
            {"account_id": "9911", "type": "Co-op Dividend Balance", "balance": 9.00},
            {"account_id": "9912", "type": "Store Credit", "balance": 40.00},
        ],
    },
    "MEM-0004": {
        "member_id": "MEM-0004",
        "name": "Sam Okonkwo",
        "phone": "(704) 555-0133",
        "email": "sam.okonkwo@example.com",
        "loyalty_number": "80204921",
        "membership_tier": "Co-op Member",
        "payment_cards": [
            {"brand": "Amex", "number": "3782 822463 10005", "exp": "07/31"},
            {"brand": "Visa", "number": "4000 0025 0000 3155", "exp": "10/29"},
        ],
        "accounts": [
            {"account_id": "7702", "type": "Co-op Dividend Balance", "balance": 211.40},
            {"account_id": "7703", "type": "Store Credit", "balance": 75.00},
        ],
    },
    "MEM-0005": {
        "member_id": "MEM-0005",
        "name": "Maya Patel",
        "phone": "(512) 555-0188",
        "email": "maya.patel@example.com",
        "loyalty_number": "80216633",
        "membership_tier": "Co-op Member",
        "payment_cards": [
            {"brand": "Discover", "number": "6011 1111 1111 1117", "exp": "01/28"},
        ],
        "accounts": [
            {"account_id": "3030", "type": "Co-op Dividend Balance", "balance": 3.20},
        ],
    },
}


ORDERS: dict[str, list[Order]] = {
    "MEM-0001": [
        {"date": "2026-05-19", "description": "TRAIL 25 BACKPACK", "amount": -89.30, "type": "debit"},
        {"date": "2026-05-18", "description": "CO-OP ANNUAL DIVIDEND PAYOUT", "amount": 18.42, "type": "credit"},
        {"date": "2026-05-16", "description": "MERINO WOOL BASE LAYER", "amount": -64.00, "type": "debit"},
        {"date": "2026-05-15", "description": "GEAR RETURN REFUND", "amount": 22.00, "type": "credit"},
        {"date": "2026-05-14", "description": "CURBSIDE PICKUP FEE", "amount": -4.95, "type": "debit"},
        {"date": "2026-05-12", "description": "OUTDOOR SCHOOL - INTRO TO BACKPACKING", "amount": -89.00, "type": "debit"},
        {"date": "2026-05-10", "description": "SUBSCRIBE & SAVE - TRAIL SNACKS", "amount": -18.99, "type": "debit"},
    ],
    "MEM-0002": [
        {"date": "2026-05-20", "description": "CO-OP ANNUAL DIVIDEND PAYOUT", "amount": 64.10, "type": "credit"},
        {"date": "2026-05-19", "description": "DOWN INSULATED JACKET", "amount": -220.00, "type": "debit"},
        {"date": "2026-05-18", "description": "TRAIL RUNNING SHOES", "amount": -135.00, "type": "debit"},
        {"date": "2026-05-17", "description": "RE/SUPPLY TRADE-IN CREDIT - USED TENT", "amount": 45.00, "type": "credit"},
        {"date": "2026-05-15", "description": "GEAR RENTAL - MOUNTAINEERING BOOTS (3-DAY)", "amount": -42.00, "type": "debit"},
    ],
    "MEM-0003": [
        {"date": "2026-05-19", "description": "HYDRATION BLADDER 2L", "amount": -34.30, "type": "debit"},
        {"date": "2026-05-18", "description": "CO-OP ANNUAL DIVIDEND PAYOUT", "amount": 9.00, "type": "credit"},
        {"date": "2026-05-15", "description": "STORE CREDIT REDEMPTION - HIKING POLES", "amount": -25.00, "type": "debit"},
    ],
    "MEM-0004": [
        {"date": "2026-05-20", "description": "4-PERSON CAMPING TENT", "amount": -410.00, "type": "debit"},
        {"date": "2026-05-19", "description": "REI CO-OP MASTERCARD SIGNUP BONUS", "amount": 100.00, "type": "credit"},
        {"date": "2026-05-19", "description": "EXPEDITED SHIPPING FEE", "amount": -15.00, "type": "debit"},
        {"date": "2026-05-18", "description": "CO-OP ANNUAL DIVIDEND PAYOUT", "amount": 211.40, "type": "credit"},
    ],
    "MEM-0005": [
        {"date": "2026-05-21", "description": "TRAIL SOCKS 3-PACK", "amount": -22.18, "type": "debit"},
        {"date": "2026-05-20", "description": "CURBSIDE PICKUP ORDER - CAMP CHAIR", "amount": -64.99, "type": "debit"},
    ],
}


STORES: list[Store] = [
    {
        "name": "REI Co-op - Market & 5th",
        "address": "550 Market St",
        "city": "San Francisco",
        "state": "CA",
        "zip_code": "94103",
        "phone": "(415) 555-0100",
        "hours": "Mon-Fri 10am-8pm, Sat-Sun 10am-7pm",
    },
    {
        "name": "REI Co-op - Embarcadero",
        "address": "1 Embarcadero Center",
        "city": "San Francisco",
        "state": "CA",
        "zip_code": "94111",
        "phone": "(415) 555-0148",
        "hours": "Mon-Fri 10am-8pm",
    },
    {
        "name": "REI Co-op - Palo Alto University Ave",
        "address": "420 University Ave",
        "city": "Palo Alto",
        "state": "CA",
        "zip_code": "94301",
        "phone": "(650) 555-0190",
        "hours": "Mon-Fri 10am-8pm, Sat-Sun 10am-6pm",
    },
    {
        "name": "REI Co-op - Midtown Manhattan",
        "address": "150 E 42nd St",
        "city": "New York",
        "state": "NY",
        "zip_code": "10017",
        "phone": "(212) 555-0220",
        "hours": "Mon-Fri 10am-8pm",
    },
    {
        "name": "REI Co-op - West Loop Chicago",
        "address": "330 W Madison St",
        "city": "Chicago",
        "state": "IL",
        "zip_code": "60606",
        "phone": "(312) 555-0167",
        "hours": "Mon-Fri 10am-8pm",
    },
    {
        "name": "REI Co-op - Downtown Austin",
        "address": "111 Congress Ave",
        "city": "Austin",
        "state": "TX",
        "zip_code": "78701",
        "phone": "(512) 555-0181",
        "hours": "Mon-Fri 10am-8pm, Sat-Sun 10am-7pm",
    },
    {
        "name": "REI Co-op - Charlotte Uptown",
        "address": "401 S Tryon St",
        "city": "Charlotte",
        "state": "NC",
        "zip_code": "28202",
        "phone": "(704) 555-0153",
        "hours": "Mon-Fri 10am-8pm",
    },
]


def find_store_by_zip(zip_code: str) -> Store | None:
    """Return the store whose zip matches; otherwise the first store in the same first-3-digit region."""
    for store in STORES:
        if store["zip_code"] == zip_code:
            return store
    prefix = zip_code[:3]
    for store in STORES:
        if store["zip_code"].startswith(prefix):
            return store
    return None
