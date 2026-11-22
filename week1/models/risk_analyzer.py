from datetime import timedelta

from enums import RiskLevels, TransactionStatuses


class RiskAnalyzer:
    def __init__(
        self,
        large_amount=50_000,
        high_amount=200_000,
        frequent_limit=5,
        frequency_minutes=5,
    ):
        self.large_amount = large_amount
        self.high_amount = high_amount
        self.frequent_limit = frequent_limit
        self.frequency_window = timedelta(minutes=frequency_minutes)
        self.suspicious_transactions = []

    def analyze(self, transaction, history):
        previous = [item for item in history if item.id != transaction.id]
        reasons = []

        if transaction.amount >= self.high_amount:
            reasons.append("сумма превышает высокий порог")
        elif transaction.amount >= self.large_amount:
            reasons.append("крупная сумма")

        completed_recipients = {
            item.recipient.id
            for item in previous
            if item.sender.id == transaction.sender.id
            and item.status == TransactionStatuses.completed
        }
        if transaction.recipient.id not in completed_recipients:
            reasons.append("перевод на новый счёт")

        recent_count = sum(
            1
            for item in previous
            if item.sender.id == transaction.sender.id
            and timedelta(0) <= transaction.created_at - item.created_at <= self.frequency_window
        )
        if recent_count + 1 >= self.frequent_limit:
            reasons.append("частые операции за короткое время")

        if 0 <= transaction.created_at.hour < 5:
            reasons.append("операция выполнена ночью")

        if transaction.amount >= self.high_amount or len(reasons) >= 2:
            level = RiskLevels.high
        elif reasons:
            level = RiskLevels.medium
        else:
            level = RiskLevels.low

        if level != RiskLevels.low and transaction not in self.suspicious_transactions:
            self.suspicious_transactions.append(transaction)

        return {"level": level, "reasons": reasons, "blocked": level == RiskLevels.high}

    def get_suspicious_transactions(self, client_id=None):
        transactions = self.suspicious_transactions
        if client_id is not None:
            transactions = [
                transaction for transaction in transactions
                if transaction.sender.client.id == client_id
                or transaction.recipient.client.id == client_id
            ]
        return transactions.copy()
