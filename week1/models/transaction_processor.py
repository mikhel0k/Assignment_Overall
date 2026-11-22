from datetime import datetime

from enums import AuditLevels, RiskLevels, TransactionStatuses
from errors import InvalidOperationError, RiskBlockedError
from models.audit_log import AuditLog
from models.exchange_rates import DEFAULT_EXCHANGE_RATES
from models.risk_analyzer import RiskAnalyzer


class TransactionProcessor:
    def __init__(
        self,
        bank=None,
        exchange_rates=None,
        external_fee_rate=0.01,
        max_retries=2,
        audit_log=None,
        risk_analyzer=None,
    ):
        self.bank = bank
        self.exchange_rates = dict(exchange_rates or DEFAULT_EXCHANGE_RATES)
        self.external_fee_rate = external_fee_rate
        self.max_retries = max_retries
        self.audit_log = audit_log or AuditLog()
        self.risk_analyzer = risk_analyzer or RiskAnalyzer()
        self.transactions = []
        self.errors = []
        self.balance_history = []

    def _currency_code(self, currency):
        return currency.value if hasattr(currency, "value") else str(currency)

    def _convert(self, amount, from_currency, to_currency):
        from_code = self._currency_code(from_currency)
        to_code = self._currency_code(to_currency)
        if from_code not in self.exchange_rates or to_code not in self.exchange_rates:
            raise InvalidOperationError("Неизвестная валюта для конвертации")
        amount_in_rubles = amount * self.exchange_rates[from_code]
        return round(amount_in_rubles / self.exchange_rates[to_code], 2)

    def _record_error(self, transaction, error, attempt):
        self.errors.append({
            "time": datetime.now(),
            "transaction_id": transaction.id,
            "attempt": attempt,
            "error": str(error) or type(error).__name__,
        })

    def _fail(self, transaction, error):
        transaction.status = TransactionStatuses.failed
        transaction.reason_for_refusal = str(error) or type(error).__name__
        transaction.completed_at = datetime.now()
        self.audit_log.log(
            AuditLevels.error,
            "transaction_failed",
            transaction.reason_for_refusal,
            transaction=transaction,
            client=transaction.sender.client,
        )

    def _execute(self, transaction):
        sender = transaction.sender
        recipient = transaction.recipient
        if transaction.transaction_type != "transfer":
            raise InvalidOperationError("Поддерживаются только переводы между счетами")
        if sender is recipient:
            raise InvalidOperationError("Нельзя перевести деньги на тот же счёт")
        if sender.currency != transaction.currency:
            raise InvalidOperationError("Валюта транзакции должна совпадать с валютой отправителя")

        risk = self.risk_analyzer.analyze(transaction, self.transactions)
        transaction.risk_level = risk["level"].value
        transaction.risk_reasons = risk["reasons"]
        risk_level = {
            RiskLevels.low: AuditLevels.info,
            RiskLevels.medium: AuditLevels.warning,
            RiskLevels.high: AuditLevels.critical,
        }[risk["level"]]
        self.audit_log.log(
            risk_level,
            "risk_analysis",
            ", ".join(risk["reasons"]) or "подозрительных признаков нет",
            transaction=transaction,
            client=sender.client,
        )
        if risk["blocked"]:
            raise RiskBlockedError("Транзакция заблокирована из-за высокого риска")

        external = self.bank is not None and (
            sender not in self.bank.accounts or recipient not in self.bank.accounts
        )
        transaction.fee = round(transaction.amount * self.external_fee_rate, 2) if external else 0
        received_amount = transaction.amount - transaction.fee
        if received_amount <= 0:
            raise InvalidOperationError("Комиссия превышает сумму перевода")
        received_amount = self._convert(received_amount, sender.currency, recipient.currency)

        sender_balance = sender.balance
        recipient_balance = recipient.balance
        try:
            sender.withdraw(transaction.amount)
            recipient.deposit(received_amount)
        except Exception:
            sender._balance = sender_balance
            recipient._balance = recipient_balance
            raise

        balance_snapshot = {
            "time": datetime.now(),
            "sender_id": sender.id,
            "recipient_id": recipient.id,
            "sender_balance": sender.balance,
            "recipient_balance": recipient.balance,
        }
        if self.bank is not None:
            balance_snapshot["bank_balance_rub"] = round(sum(
                account.balance * self.exchange_rates[self._currency_code(account.currency)]
                for account in self.bank.accounts
            ), 2)
        self.balance_history.append(balance_snapshot)

    def process_transaction(self, transaction):
        if transaction not in self.transactions:
            self.transactions.append(transaction)

        transaction.status = TransactionStatuses.processing
        transaction.started_at = transaction.started_at or datetime.now()
        self.audit_log.log(
            AuditLevels.info,
            "transaction_started",
            transaction=transaction,
            client=transaction.sender.client,
        )
        max_attempts = self.max_retries + 1

        for attempt in range(1, max_attempts + 1):
            transaction.attempts = attempt
            try:
                self._execute(transaction)
                transaction.status = TransactionStatuses.completed
                transaction.reason_for_refusal = None
                transaction.completed_at = datetime.now()
                self.audit_log.log(
                    AuditLevels.info,
                    "transaction_completed",
                    transaction=transaction,
                    client=transaction.sender.client,
                )
                return transaction
            except (TimeoutError, ConnectionError) as error:
                self._record_error(transaction, error, attempt)
                self.audit_log.log(
                    AuditLevels.warning,
                    "transaction_retry",
                    f"Попытка {attempt}: {error}",
                    transaction=transaction,
                    client=transaction.sender.client,
                )
                if attempt < max_attempts:
                    continue
                self._fail(transaction, error)
                return transaction
            except RiskBlockedError as error:
                self._record_error(transaction, error, attempt)
                transaction.status = TransactionStatuses.blocked
                transaction.reason_for_refusal = str(error)
                transaction.completed_at = datetime.now()
                self.audit_log.log(
                    AuditLevels.critical,
                    "transaction_blocked",
                    transaction.reason_for_refusal,
                    transaction=transaction,
                    client=transaction.sender.client,
                )
                return transaction
            except Exception as error:
                self._record_error(transaction, error, attempt)
                self._fail(transaction, error)
                return transaction

    def process_queue(self, queue, current_time=None):
        processed = []
        while True:
            transaction = queue.next_transaction(current_time)
            if transaction is None:
                return processed
            processed.append(self.process_transaction(transaction))
