from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

from enums import AccountCurrency
from models.bank import Bank
from models.bank_account import BankAccount
from models.client import Client
from models.premium_account import PremiumAccount
from models.report_builder import ReportBuilder
from models.transaction import Transaction
from models.transaction_processor import TransactionProcessor
from models.transaction_queue import TransactionQueue


bank = Bank()
currencies = list(AccountCurrency)
clients = []
accounts = []

for index in range(6):
    client = Client(
        f"Client{index + 1}",
        "Demo",
        f"client{index + 1}@example.com",
        f"+700000000{index + 1:02d}",
        "demo-password",
        f"passport-{index + 1}",
        20 + index,
    )
    bank.add_client(client)
    clients.append(client)

    account_currency = currencies[index % len(currencies)]
    ordinary_account = bank.open_account(client, BankAccount, currency=account_currency)
    premium_account = bank.open_account(client, PremiumAccount, currency=account_currency)
    ordinary_account.deposit(80_000)
    premium_account.deposit(200_000)
    accounts.extend((ordinary_account, premium_account))

transactions = []
base_time = datetime.now()
for index in range(27):
    sender = accounts[index % 8]
    recipient = accounts[(index * 3 + 1) % 8]
    amount = 300 + (index % 6) * 250
    transaction = Transaction("transfer", amount, sender.currency, sender, recipient)
    transaction.created_at = base_time + timedelta(minutes=index * 10)
    transactions.append(transaction)

for index in range(5):
    transaction = Transaction(
        "transfer", 400, accounts[1].currency, accounts[1], accounts[4]
    )
    transaction.created_at = base_time + timedelta(minutes=300, seconds=index * 10)
    transactions.append(transaction)

large_transfer = Transaction(
    "transfer", 60_000, accounts[1].currency, accounts[1], accounts[9]
)
large_transfer.created_at = base_time + timedelta(minutes=275)
transactions.append(large_transfer)

night_transfer = Transaction(
    "transfer", 1_000, accounts[1].currency, accounts[1], accounts[4]
)
night_transfer.created_at = datetime.now().replace(hour=2, minute=30)
transactions.append(night_transfer)

insufficient_transfer = Transaction(
    "transfer", 51_000, accounts[0].currency, accounts[0], accounts[1]
)
insufficient_transfer.created_at = base_time + timedelta(minutes=360)
transactions.append(insufficient_transfer)

frozen_account = accounts[10]
bank.freeze_account(frozen_account)
frozen_transfer = Transaction(
    "transfer", 500, accounts[0].currency, accounts[0], frozen_account
)
frozen_transfer.created_at = base_time + timedelta(minutes=370)
transactions.append(frozen_transfer)

queue = TransactionQueue()
for transaction in transactions:
    queue.add(transaction, priority=10 if transaction is large_transfer else 0)

processor = TransactionProcessor(bank)
print("Добавлено в очередь:", len(queue.transactions))
processed = bank.process_transaction_queue(queue, processor)
print("Обработано:", len(processed))

status_counts = Counter(transaction.status.value for transaction in processed)
print("Статистика:", dict(status_counts))
print("Ошибок обработки:", len(processor.errors))
print("Причины ошибок:", dict(Counter(error["error"] for error in processor.errors)))
print("Событий в журнале:", len(processor.audit_log.entries))
print("Всего подозрительных транзакций:", len(processor.risk_analyzer.get_suspicious_transactions()))
print("Факторы риска:", dict(Counter(
    reason for transaction in processed for reason in transaction.risk_reasons
)))

print("\nСчета первого клиента:")
for account in bank.search_accounts(clients[0]):
    print(account)

client_history = [
    transaction for transaction in processor.transactions
    if transaction.sender.client.id == clients[0].id
    or transaction.recipient.client.id == clients[0].id
]
print("\nИстория транзакций первого клиента:", len(client_history))
for transaction in client_history[:5]:
    print(transaction.id, transaction.status.value, transaction.amount, transaction.currency.value)

print("\nПодозрительные операции:")
for transaction in processor.risk_analyzer.get_suspicious_transactions()[:5]:
    print(transaction.id, transaction.risk_level, ", ".join(transaction.risk_reasons))

ranking = sorted(
    (
        (
            client,
            sum(
                account.balance * processor.exchange_rates[account.currency.value]
                for account in client.accounts
            ),
        )
        for client in clients
    ),
    key=lambda item: item[1],
    reverse=True,
)[:3]
print("\nТоп-3 клиентов:")
for client, balance in ranking:
    print(client.name, client.surname, round(balance, 2), "RUB")

total_balance = sum(
    account.balance * processor.exchange_rates[account.currency.value]
    for account in bank.accounts
)
print("Общий баланс в RUB:", round(total_balance, 2))

print("\nСобытия очереди:", len(processor.audit_log.filter(action="transaction_queued")))
print("События исполнения:", len(processor.audit_log.filter(action="transaction_completed")))
print("События отказа:", len(processor.audit_log.filter(action="transaction_failed")))
print("События блокировки:", len(processor.audit_log.filter(action="transaction_blocked")))

report_builder = ReportBuilder(processor.exchange_rates)
bank_report = report_builder.build_bank_report(bank, processor)
client_report = report_builder.build_client_report(clients[0], processor.transactions)
risk_report = report_builder.build_risk_report(processor.transactions, processor.audit_log)
output_directory = Path(__file__).resolve().parent / "output"

text_report = report_builder.build_text_report({
    "total_balance_rub": bank_report["total_balance_rub"],
    "transaction_statistics": bank_report["transaction_statistics"],
    "top_clients": bank_report["top_clients"],
})
(output_directory / "bank_report.txt").parent.mkdir(parents=True, exist_ok=True)
(output_directory / "bank_report.txt").write_text(text_report, encoding="utf-8")
report_builder.export_to_json(bank_report, output_directory / "bank_report.json")
report_builder.export_to_json(client_report, output_directory / "client_report.json")
report_builder.export_to_json(risk_report, output_directory / "risk_report.json")
report_builder.export_to_csv(
    {"transactions": bank_report["transactions"]},
    output_directory / "transactions.csv",
)
processor.audit_log.save_to_file(output_directory / "audit_log.json")
chart_paths = report_builder.save_charts(bank_report, output_directory / "charts")

print("\nТекстовый отчёт:")
print(text_report)
print("\nОтчёты сохранены в:", output_directory)
print("Графики:", ", ".join(path.name for path in chart_paths))
