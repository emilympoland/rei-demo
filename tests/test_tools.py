"""Tests for the concierge tool layer."""

from __future__ import annotations

import pytest

from concierge.mock_data import MEMBERS
from concierge.tools import member_lookup_by_loyalty_number


def test_lookup_by_known_loyalty_number() -> None:
    member = member_lookup_by_loyalty_number.invoke({"loyalty_number": "80214477"})
    assert member["member_id"] == "MEM-0001"
    assert member == dict(MEMBERS["MEM-0001"])


def test_lookup_normalizes_separators() -> None:
    member = member_lookup_by_loyalty_number.invoke({"loyalty_number": "8021 4477"})
    assert member["member_id"] == "MEM-0001"


def test_lookup_unknown_loyalty_number_raises() -> None:
    with pytest.raises(ValueError, match="8 digits"):
        member_lookup_by_loyalty_number.invoke({"loyalty_number": "00000000"})
