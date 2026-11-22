from datetime import datetime

from enums import AccountCurrency, TransactionStatuses
from models.bank import Bank
from models.bank_account import BankAccount
from models.client import Client
from models.premium_account import PremiumAccount
from models.transaction import Transaction
from models.transaction_processor import TransactionProcessor
from models.transaction_queue import TransactionQueue


bank = Bank()
sender_client = Client("Demo", "Premium", "premium@example.com", "+70000000001", "pass", "passport-1", 30)
first_recipient_client = Client("Demo", "Known", "known@example.com", "+70000000002", "pass", "passport-2", 28)
new_recipient_client = Client("Demo", "New", "new@example.com", "+70000000003", "pass", "passport-3", 25)
for client in (sender_client, first_recipient_client, new_recipient_client):
    bank.add_client(client)

sender = bank.open_account(sender_client, PremiumAccount, currency=AccountCurrency.RUB)
known_recipient = bank.open_account(first_recipient_client, BankAccount, currency=AccountCurrency.RUB)
new_recipient = bank.open_account(new_recipient_client, BankAccount, currency=AccountCurrency.RUB)
sender.deposit(300_000)

transactions = [
    Transaction("transfer", 500, AccountCurrency.RUB, sender, known_recipient),
    Transaction("transfer", 500, AccountCurrency.RUB, sender, known_recipient),
    Transaction("transfer", 60_000, AccountCurrency.RUB, sender, new_recipient),
    Transaction("transfer", 250, AccountCurrency.RUB, sender, known_recipient),
]
transactions[-1].created_at = datetime.now().replace(hour=2, minute=15)

queue = TransactionQueue()
for transaction in transactions:
    queue.add(transaction)

processor = TransactionProcessor(bank)
bank.process_transaction_queue(queue, processor)

for transaction in transactions:
    print(
        transaction.id,
        transaction.status.value,
        transaction.risk_level,
        ", ".join(transaction.risk_reasons) or "обычная операция",
    )

print("Подозрительных операций:", len(processor.risk_analyzer.get_suspicious_transactions()))
print("Предупреждений в журнале:", len(processor.audit_log.filter(level="warning")))
print("Высокорисковых блокировок:", sum(tx.status == TransactionStatuses.blocked for tx in transactions))
