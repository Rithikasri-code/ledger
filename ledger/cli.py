import argparse
import sys
import json
from .models import AccountType, JournalEntry, EntryDirection
from .engine import DoubleEntryEngine
from .storage import Storage

def main():
    parser = argparse.ArgumentParser(description="Ledger Double-Entry Accounting Core CLI")
    parser.add_argument("--db", default="ledger.db", help="Path to SQLite database file")
    subparsers = parser.add_subparsers(dest="command")

    acc_parser = subparsers.add_parser("create-account")
    acc_parser.add_argument("--name", required=True)
    acc_parser.add_argument("--type", choices=["ASSET", "LIABILITY", "EQUITY", "REVENUE", "EXPENSE"], required=True)
    acc_parser.add_argument("--currency", default="USD")

    tx_parser = subparsers.add_parser("transfer")
    tx_parser.add_argument("--from-acc", required=True)
    tx_parser.add_argument("--to-acc", required=True)
    tx_parser.add_argument("--amount-cents", type=int, required=True)
    tx_parser.add_argument("--desc", default="Fund Transfer")

    bal_parser = subparsers.add_parser("balance")
    bal_parser.add_argument("--acc", required=True)

    subparsers.add_parser("trial-balance")
    subparsers.add_parser("audit")

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(0)

    storage = Storage(args.db)
    engine = DoubleEntryEngine(storage)

    if args.command == "create-account":
        acc = engine.create_account(args.name, AccountType(args.type), args.currency)
        print(f"Created Account ID: {acc.id} | Name: {acc.name} | Type: {acc.account_type.value} | Currency: {acc.currency}")

    elif args.command == "transfer":
        entries = [
            JournalEntry(account_id=args.to_acc, direction=EntryDirection.DEBIT, amount_cents=args.amount_cents),
            JournalEntry(account_id=args.from_acc, direction=EntryDirection.CREDIT, amount_cents=args.amount_cents),
        ]
        tx = engine.post_transaction(args.desc, entries)
        print(f"Posted Transaction ID: {tx.id} | Hash: {tx.hash[:16]}... | Timestamp: {tx.timestamp}")

    elif args.command == "balance":
        bal = engine.get_account_balance(args.acc)
        acc = storage.get_account(args.acc)
        curr = acc.currency if acc else ""
        print(f"Account: {args.acc} | Balance: {bal / 100:.2f} {curr} ({bal} cents)")

    elif args.command == "trial-balance":
        tb = engine.get_trial_balance()
        print("-" * 75)
        print(f"{'Account ID':<18} | {'Name':<20} | {'Type':<10} | {'Balance':<15}")
        print("-" * 75)
        for acc_id, data in tb.items():
            print(f"{acc_id:<18} | {data['name']:<20} | {data['type']:<10} | {data['balance_formatted']:<15}")
        print("-" * 75)

    elif args.command == "audit":
        valid, count = engine.verify_audit_chain()
        print(f"Cryptographic Audit Verification: {'PASSED' if valid else 'FAILED'} ({count} transactions validated)")

if __name__ == "__main__":
    main()
