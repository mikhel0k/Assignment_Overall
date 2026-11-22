from datetime import datetime
from math import isfinite
from uuid import uuid4

from enums import TransactionStatuses
from errors import InvalidOperationError


class Transaction:
    def __init__(self, transaction_type, amount, currency, sender, recipient, fee=0):
        if not transaction_type:
            raise InvalidOperationError("Не указан тип транзакции")
        if type(amount) not in (int, float) or amount <= 0 or not isfinite(amount):
            raise InvalidOperationError("Сумма должна быть положительным числом")
        if type(fee) not in (int, float) or fee < 0 or not isfinite(fee):
            raise InvalidOperationError("Комиссия не может быть отрицательной")
        if sender is None or recipient is None:
            raise InvalidOperationError("Нужны счета отправителя и получателя")

        self.id = uuid4().hex[:8]
        self.transaction_type = transaction_type
        self.amount = amount
        self.currency = currency
        self.fee = fee
        self.sender = sender
        self.recipient = recipient
        self.status = TransactionStatuses.created
        self.reason_for_refusal = None
        self.created_at = datetime.now()
        self.scheduled_at = None
        self.started_at = None
        self.completed_at = None
        self.priority = 0
        self.attempts = 0
        self.risk_level = None
        self.risk_reasons = []
