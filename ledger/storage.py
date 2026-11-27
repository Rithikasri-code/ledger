import sqlite3
import threading
from typing import List, Optional, Tuple, Dict
from .models import Account, AccountType, JournalEntry, Transaction, EntryDirection

class Storage:
    def __init__(self, db_path: str = ":memory:"):
        self.db_path = db_path
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._init_db()

    def _init_db(self):
        with self._lock:
            self._conn.execute("""
                CREATE TABLE IF NOT EXISTS accounts (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    account_type TEXT NOT NULL,
                    currency TEXT NOT NULL
                )
            """)
            self._conn.execute("""
                CREATE TABLE IF NOT EXISTS transactions (
                    id TEXT PRIMARY KEY,
                    timestamp TEXT NOT NULL,
                    description TEXT NOT NULL,
                    prev_hash TEXT NOT NULL,
                    hash TEXT NOT NULL
                )
            """)
            self._conn.execute("""
                CREATE TABLE IF NOT EXISTS journal_entries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    transaction_id TEXT NOT NULL,
                    account_id TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    amount_cents INTEGER NOT NULL,
                    FOREIGN KEY(transaction_id) REFERENCES transactions(id),
                    FOREIGN KEY(account_id) REFERENCES accounts(id)
                )
            """)
            self._conn.commit()

    def add_account(self, account: Account):
        with self._lock:
            self._conn.execute(
                "INSERT INTO accounts (id, name, account_type, currency) VALUES (?, ?, ?, ?)",
                (account.id, account.name, account.account_type.value, account.currency)
            )
            self._conn.commit()

    def get_account(self, account_id: str) -> Optional[Account]:
        with self._lock:
            cursor = self._conn.cursor()
            cursor.execute("SELECT id, name, account_type, currency FROM accounts WHERE id = ?", (account_id,))
            row = cursor.fetchone()
            if not row:
                return None
            return Account(id=row[0], name=row[1], account_type=AccountType(row[2]), currency=row[3])

    def list_accounts(self) -> List[Account]:
        with self._lock:
            cursor = self._conn.cursor()
            cursor.execute("SELECT id, name, account_type, currency FROM accounts ORDER BY id ASC")
            return [Account(id=r[0], name=r[1], account_type=AccountType(r[2]), currency=r[3]) for r in cursor.fetchall()]

    def get_last_transaction_hash(self) -> str:
        with self._lock:
            cursor = self._conn.cursor()
            cursor.execute("SELECT hash FROM transactions ORDER BY rowid DESC LIMIT 1")
            row = cursor.fetchone()
            return row[0] if row else "0" * 64

    def add_transaction(self, tx: Transaction):
        with self._lock:
            self._conn.execute(
                "INSERT INTO transactions (id, timestamp, description, prev_hash, hash) VALUES (?, ?, ?, ?, ?)",
                (tx.id, tx.timestamp, tx.description, tx.prev_hash, tx.hash)
            )
            for entry in tx.entries:
                self._conn.execute(
                    "INSERT INTO journal_entries (transaction_id, account_id, direction, amount_cents) VALUES (?, ?, ?, ?)",
                    (tx.id, entry.account_id, entry.direction.value, entry.amount_cents)
                )
            self._conn.commit()

    def get_entries_for_account(self, account_id: str) -> List[JournalEntry]:
        with self._lock:
            cursor = self._conn.cursor()
            cursor.execute(
                "SELECT account_id, direction, amount_cents FROM journal_entries WHERE account_id = ?",
                (account_id,)
            )
            return [JournalEntry(account_id=r[0], direction=EntryDirection(r[1]), amount_cents=r[2]) for r in cursor.fetchall()]

    def get_all_transactions(self) -> List[Transaction]:
        with self._lock:
            cursor = self._conn.cursor()
            cursor.execute("SELECT id, timestamp, description, prev_hash, hash FROM transactions ORDER BY rowid ASC")
            tx_rows = cursor.fetchall()
            txs = []
            for r in tx_rows:
                cursor.execute(
                    "SELECT account_id, direction, amount_cents FROM journal_entries WHERE transaction_id = ?",
                    (r[0],)
                )
                entries = [JournalEntry(account_id=er[0], direction=EntryDirection(er[1]), amount_cents=er[2]) for er in cursor.fetchall()]
                txs.append(Transaction(id=r[0], timestamp=r[1], description=r[2], prev_hash=r[3], hash=r[4], entries=entries))
            return txs
