import hashlib
import json
import uuid
import datetime
from typing import List, Dict, Tuple, Optional
from .models import Account, AccountType, JournalEntry, Transaction, EntryDirection
from .storage import Storage

class DoubleEntryEngine:
    def __init__(self, storage: Optional[Storage] = None):
        self.storage = storage or Storage()

    def create_account(self, name: str, account_type: AccountType, currency: str = "USD") -> Account:
        account_id = f"acc_{uuid.uuid4().hex[:12]}"
        acc = Account(id=account_id, name=name, account_type=account_type, currency=currency.upper())
        self.storage.add_account(acc)
        return acc

    def post_transaction(self, description: str, entries: List[JournalEntry]) -> Transaction:
        if len(entries) < 2:
            raise ValueError("Transaction must contain at least two entries")

        total_debits = sum(e.amount_cents for e in entries if e.direction == EntryDirection.DEBIT)
        total_credits = sum(e.amount_cents for e in entries if e.direction == EntryDirection.CREDIT)

        if total_debits != total_credits:
            raise ValueError(f"Unbalanced transaction: debits={total_debits} credits={total_credits}")

        if any(e.amount_cents <= 0 for e in entries):
            raise ValueError("Entry amounts must be strictly positive integers")

        currencies = set()
        for e in entries:
            acc = self.storage.get_account(e.account_id)
            if not acc:
                raise ValueError(f"Account {e.account_id} not found")
            currencies.add(acc.currency)

        if len(currencies) > 1:
            raise ValueError("Multi-currency journal entries require explicit currency exchange leg")

        tx_id = f"tx_{uuid.uuid4().hex[:16]}"
        timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
        prev_hash = self.storage.get_last_transaction_hash()

        payload = {
            "id": tx_id,
            "timestamp": timestamp,
            "description": description,
            "prev_hash": prev_hash,
            "entries": [{"account": e.account_id, "dir": e.direction.value, "amount": e.amount_cents} for e in entries]
        }
        computed_hash = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()

        tx = Transaction(
            id=tx_id,
            timestamp=timestamp,
            description=description,
            entries=entries,
            prev_hash=prev_hash,
            hash=computed_hash
        )
        self.storage.add_transaction(tx)
        return tx

    def get_account_balance(self, account_id: str) -> int:
        acc = self.storage.get_account(account_id)
        if not acc:
            raise ValueError(f"Account {account_id} does not exist")

        entries = self.storage.get_entries_for_account(account_id)
        debit_sum = sum(e.amount_cents for e in entries if e.direction == EntryDirection.DEBIT)
        credit_sum = sum(e.amount_cents for e in entries if e.direction == EntryDirection.CREDIT)

        if acc.account_type in (AccountType.ASSET, AccountType.EXPENSE):
            return debit_sum - credit_sum
        else:
            return credit_sum - debit_sum

    def get_trial_balance(self) -> Dict[str, Dict]:
        accounts = self.storage.list_accounts()
        result = {}
        for acc in accounts:
            balance = self.get_account_balance(acc.id)
            result[acc.id] = {
                "name": acc.name,
                "type": acc.account_type.value,
                "currency": acc.currency,
                "balance_cents": balance,
                "balance_formatted": f"{balance / 100:.2f} {acc.currency}"
            }
        return result

    def verify_audit_chain(self) -> Tuple[bool, int]:
        txs = self.storage.get_all_transactions()
        prev = "0" * 64
        verified_count = 0

        for tx in txs:
            if tx.prev_hash != prev:
                return False, verified_count
            payload = {
                "id": tx.id,
                "timestamp": tx.timestamp,
                "description": tx.description,
                "prev_hash": tx.prev_hash,
                "entries": [{"account": e.account_id, "dir": e.direction.value, "amount": e.amount_cents} for e in tx.entries]
            }
            recomputed = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
            if recomputed != tx.hash:
                return False, verified_count
            prev = tx.hash
            verified_count += 1

        return True, verified_count
