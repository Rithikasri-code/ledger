import enum
from dataclasses import dataclass
from typing import List, Optional

class AccountType(str, enum.Enum):
    ASSET = "ASSET"
    LIABILITY = "LIABILITY"
    EQUITY = "EQUITY"
    REVENUE = "REVENUE"
    EXPENSE = "EXPENSE"

class EntryDirection(str, enum.Enum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"

@dataclass
class Account:
    id: str
    name: str
    account_type: AccountType
    currency: str

@dataclass
class JournalEntry:
    account_id: str
    direction: EntryDirection
    amount_cents: int

@dataclass
class Transaction:
    id: str
    timestamp: str
    description: str
    entries: List[JournalEntry]
    prev_hash: str
    hash: str
