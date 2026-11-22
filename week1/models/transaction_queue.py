from datetime import datetime

from enums import TransactionStatuses
from errors import InvalidOperationError


class TransactionQueue:
    def __init__(self):
        self._queue = []
        self._transactions = []
        self._next_order = 0

    @property
    def transactions(self):
        return self._transactions.copy()

    @property
    def pending(self):
        return [item[2] for item in self._queue]

    def __len__(self):
        return len(self._queue)

    def add(self, transaction, priority=0, scheduled_at=None):
        if type(priority) is not int:
            raise InvalidOperationError("Приоритет должен быть целым числом")
        if scheduled_at is not None and not isinstance(scheduled_at, datetime):
            raise InvalidOperationError("Время отложенной операции должно быть datetime")

        transaction.priority = priority
        transaction.scheduled_at = scheduled_at
        transaction.status = TransactionStatuses.queued
        self._queue.append((priority, self._next_order, transaction))
        self._transactions.append(transaction)
        self._next_order += 1
        return transaction

    def next_transaction(self, current_time=None):
        current_time = current_time or datetime.now()
        ready = [
            item for item in self._queue
            if item[2].scheduled_at is None or item[2].scheduled_at <= current_time
        ]
        if not ready:
            return None

        selected = min(ready, key=lambda item: (-item[0], item[1]))
        self._queue.remove(selected)
        return selected[2]

    def cancel(self, transaction_id):
        if hasattr(transaction_id, "id"):
            transaction_id = transaction_id.id
        for item in self._queue:
            transaction = item[2]
            if transaction.id == transaction_id:
                self._queue.remove(item)
                transaction.status = TransactionStatuses.cancelled
                transaction.completed_at = datetime.now()
                transaction.reason_for_refusal = "Транзакция отменена"
                return transaction
        return None


