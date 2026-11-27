import pytest
from ledger.models import AccountType, JournalEntry, EntryDirection
from ledger.storage import Storage
from ledger.engine import DoubleEntryEngine

def test_account_creation_and_retrieval():
    storage = Storage()
    engine = DoubleEntryEngine(storage)

    acc1 = engine.create_account("Operating Cash", AccountType.ASSET, "USD")
    acc2 = engine.create_account("Accounts Payable", AccountType.LIABILITY, "USD")

    assert acc1.id.startswith("acc_")
    assert acc2.account_type == AccountType.LIABILITY
    assert len(storage.list_accounts()) == 2

def test_balanced_transaction_posting():
    storage = Storage()
    engine = DoubleEntryEngine(storage)

    cash = engine.create_account("Cash", AccountType.ASSET, "USD")
    revenue = engine.create_account("Sales Revenue", AccountType.REVENUE, "USD")

    entries = [
        JournalEntry(account_id=cash.id, direction=EntryDirection.DEBIT, amount_cents=10000),
        JournalEntry(account_id=revenue.id, direction=EntryDirection.CREDIT, amount_cents=10000),
    ]

    tx = engine.post_transaction("Customer Invoice Payment", entries)
    assert tx.id.startswith("tx_")
    assert len(tx.hash) == 64

    assert engine.get_account_balance(cash.id) == 10000
    assert engine.get_account_balance(revenue.id) == 10000

def test_unbalanced_transaction_rejected():
    storage = Storage()
    engine = DoubleEntryEngine(storage)

    cash = engine.create_account("Cash", AccountType.ASSET, "USD")
    revenue = engine.create_account("Sales Revenue", AccountType.REVENUE, "USD")

    entries = [
        JournalEntry(account_id=cash.id, direction=EntryDirection.DEBIT, amount_cents=10000),
        JournalEntry(account_id=revenue.id, direction=EntryDirection.CREDIT, amount_cents=9000),
    ]

    with pytest.raises(ValueError, match="Unbalanced transaction"):
        engine.post_transaction("Invalid", entries)

def test_cryptographic_audit_chain_verification():
    storage = Storage()
    engine = DoubleEntryEngine(storage)

    cash = engine.create_account("Cash", AccountType.ASSET, "USD")
    equity = engine.create_account("Founder Equity", AccountType.EQUITY, "USD")

    tx1 = engine.post_transaction("Initial Capital", [
        JournalEntry(account_id=cash.id, direction=EntryDirection.DEBIT, amount_cents=500000),
        JournalEntry(account_id=equity.id, direction=EntryDirection.CREDIT, amount_cents=500000),
    ])

    tx2 = engine.post_transaction("Second Contribution", [
        JournalEntry(account_id=cash.id, direction=EntryDirection.DEBIT, amount_cents=200000),
        JournalEntry(account_id=equity.id, direction=EntryDirection.CREDIT, amount_cents=200000),
    ])

    assert tx2.prev_hash == tx1.hash

    valid, count = engine.verify_audit_chain()
    assert valid is True
    assert count == 2
