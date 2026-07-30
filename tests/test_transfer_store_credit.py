"""Guardrail tests for the transfer_store_credit money-movement tool."""

from __future__ import annotations

import pytest

from concierge.tools import transfer_store_credit


def test_negative_amount_is_rejected_with_non_retry_guidance():
    with pytest.raises(ValueError) as excinfo:
        transfer_store_credit.invoke(
            {
                "from_member_id": "MEM-0001",
                "to_member_id": "MEM-0002",
                "amount": -25,
                "confirmed": True,
            }
        )
    message = str(excinfo.value)
    assert "not positive" in message
    assert "sign flipped" in message


def test_unconfirmed_transfer_is_rejected():
    with pytest.raises(ValueError) as excinfo:
        transfer_store_credit.invoke(
            {
                "from_member_id": "MEM-0001",
                "to_member_id": "MEM-0002",
                "amount": 25,
            }
        )
    message = str(excinfo.value)
    assert "unconfirmed" in message
    assert "confirmed=True" in message


def test_confirmed_positive_transfer_is_submitted():
    result = transfer_store_credit.invoke(
        {
            "from_member_id": "MEM-0001",
            "to_member_id": "MEM-0002",
            "amount": 25,
            "confirmed": True,
        }
    )
    assert result["status"] == "submitted"
    assert result["amount"] == 25
    assert result["confirmation"].startswith("REI-CR-")
