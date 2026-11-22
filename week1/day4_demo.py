from datetime import datetime, timedelta

from enums import AccountCurrency, TransactionStatuses
from models.bank import Bank
from models.bank_account import BankAccount
from models.client import Client
from models.premium_account import PremiumAccount
from models.risk_analyzer import RiskAnalyzer
from models.transaction import Transaction
from models.transaction_processor import TransactionProcessor
from models.transaction_queue import TransactionQueue


class DemoTransactionProcessor(TransactionProcessor):
    def __init__(self, *args, retry_transaction_id=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.retry_transaction_id = retry_transaction_id

    def _execute(self, transaction):
        if transaction.id == self.retry_transaction_id and transaction.attempts == 1:
            raise ConnectionError("Временная ошибка соединения")
        super()._execute(transaction)


bank = Bank()
sender_client = Client("Demo", "Sender", "sender@example.com", "+70000000001", "pass", "passport-1", 25)
recipient_client = Client("Demo", "Recipient", "recipient@example.com", "+70000000002", "pass", "passport-2", 25)
external_client = Client("External", "Recipient", "external@example.com", "+70000000003", "pass", "passport-3", 25)
for client in (sender_client, recipient_client):
    bank.add_client(client)

sender = bank.open_account(sender_client, BankAccount, currency=AccountCurrency.RUB)
recipient = bank.open_account(recipient_client, BankAccount, currency=AccountCurrency.RUB)
frozen_recipient = bank.open_account(recipient_client, BankAccount, currency=AccountCurrency.RUB)
bank.freeze_account(frozen_recipient)
external_recipient = BankAccount(external_client, currency=AccountCurrency.USD)
sender.deposit(10_000)

transactions = [
    Transaction("transfer", 100, AccountCurrency.RUB, sender, recipient)
    for _ in range(8)
]
transactions.append(Transaction("transfer", 500, AccountCurrency.RUB, sender, external_recipient))
transactions.append(Transaction("transfer", 100, AccountCurrency.RUB, sender, frozen_recipient))

queue = TransactionQueue()
for index, transaction in enumerate(transactions):
    queue.add(transaction, priority=5 if index == 3 else 0)

delayed_transaction = Transaction("transfer", 200, AccountCurrency.RUB, sender, recipient)
delayed_queue = TransactionQueue()
delayed_queue.add(delayed_transaction, scheduled_at=datetime.now() + timedelta(days=1))
delayed_waiting = delayed_queue.next_transaction(datetime.now()) is None
cancelled = delayed_queue.cancel(delayed_transaction.id)

processor = DemoTransactionProcessor(
    bank,
    retry_transaction_id=transactions[0].id,
    risk_analyzer=RiskAnalyzer(
        large_amount=1_000_000,
        high_amount=1_000_000,
        frequent_limit=100,
    ),
)
completed = processor.process_queue(queue)

print("Создано транзакций:", len(transactions))
print("Выполнено из очереди:", len(completed))
print("Повторных попыток у первой:", transactions[0].attempts)
print("Внешняя комиссия:", transactions[8].fee, AccountCurrency.RUB.value)
print("Завершено:", sum(tx.status == TransactionStatuses.completed for tx in completed))
print("Отклонено:", sum(tx.status == TransactionStatuses.failed for tx in completed))
print("Отложена и не взята раньше времени:", delayed_waiting)
print("Отложенная транзакция отменена:", cancelled.status == TransactionStatuses.cancelled)
for transaction in completed:
    print(transaction.id, transaction.status.value, transaction.reason_for_refusal or "успешно")

premium_sender = bank.open_account(
    sender_client, PremiumAccount, currency=AccountCurrency.RUB
)
premium_sender.deposit(50)
premium_sender.withdraw(151)
balance_before_transfer = premium_sender.balance
overdraft_transaction = Transaction(
    "transfer", 100, AccountCurrency.RUB, premium_sender, recipient
)
overdraft_result = processor.process_transaction(overdraft_transaction)
print(
    "Премиум-перевод при отрицательном балансе:",
    overdraft_result.status.value,
    balance_before_transfer,
    "->",
    premium_sender.balance,
)
