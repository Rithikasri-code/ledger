# Ledger: Double-Entry Accounting Core and Financial Audit CLI

Ledger is an immutable, transactionally isolated double-entry accounting engine and command-line tool implemented in Python. It enforces strict mathematical invariants where debits equal credits across all financial journals, prevents double-spending, and maintains a SHA-256 cryptographic hash chain verifying transactional integrity.

## Architecture

```mermaid
flowchart TD
    Client["Ledger CLI / Application Layer"] --> Engine["DoubleEntryEngine Core"]
    Engine --> Verification["Double-Entry Invariant Validator\n(Sum of Debits == Sum of Credits)"]
    Verification --> HashChain["SHA-256 Cryptographic Audit Chaining\n(Hash_n = SHA256(Tx_n, Hash_{n-1}))"]
    HashChain --> Storage["Storage Layer (ACID SQLite WAL)"]
    Storage --> Accounts["Accounts Table"]
    Storage --> Transactions["Transactions Table"]
    Storage --> Entries["Journal Entries Table"]
```

## Features

- Double-Entry Invariants: Rejects any transaction where total debits do not match total credits.
- Integer Penny Accounting: Stores all balances and amounts in integer cents, avoiding IEEE-754 floating-point rounding errors.
- Cryptographic Audit Trail: Each transaction records a SHA-256 digest linked to the prior transaction hash, enabling instantaneous tamper-detection.
- Full Chart of Accounts: Native support for Asset, Liability, Equity, Revenue, and Expense classifications.
- Comprehensive CLI: Commands to create accounts, execute transfers, query balances, render trial balances, and verify cryptographic audit chains.

## Command Line Usage

### 1. Create Accounts
```bash
python -m ledger.cli create-account --name "Operating Cash" --type ASSET --currency USD
python -m ledger.cli create-account --name "Sales Revenue" --type REVENUE --currency USD
```

### 2. Post a Double-Entry Transfer
```bash
python -m ledger.cli transfer --from-acc acc_01 --to-acc acc_02 --amount-cents 15000 --desc "Invoice Payment"
```

### 3. Check Account Balance
```bash
python -m ledger.cli balance --acc acc_01
```

### 4. Render Trial Balance Table
```bash
python -m ledger.cli trial-balance
```

### 5. Verify Cryptographic Audit Chain
```bash
python -m ledger.cli audit
```

## Running Unit Tests

```bash
pytest tests/ -v
```

## License

MIT License
