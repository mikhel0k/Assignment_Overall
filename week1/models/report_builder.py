import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

from enums import AuditLevels, RiskLevels
from models.exchange_rates import DEFAULT_EXCHANGE_RATES


class ReportBuilder:
    def __init__(self, exchange_rates=None):
        self.exchange_rates = dict(exchange_rates or DEFAULT_EXCHANGE_RATES)

    def _currency_code(self, currency):
        return currency.value if hasattr(currency, "value") else str(currency)

    def _to_rubles(self, amount, currency):
        return amount * self.exchange_rates[self._currency_code(currency)]

    def _transaction_info(self, transaction):
        return {
            "id": transaction.id,
            "type": transaction.transaction_type,
            "amount": transaction.amount,
            "currency": self._currency_code(transaction.currency),
            "fee": transaction.fee,
            "sender_account": transaction.sender.id,
            "sender_client": transaction.sender.client.id,
            "recipient_account": transaction.recipient.id,
            "recipient_client": transaction.recipient.client.id,
            "status": transaction.status.value,
            "reason": transaction.reason_for_refusal,
            "risk_level": transaction.risk_level,
            "risk_reasons": transaction.risk_reasons,
            "attempts": transaction.attempts,
            "created_at": transaction.created_at,
            "completed_at": transaction.completed_at,
        }

    def build_client_report(self, client, transactions):
        accounts = [
            {
                "id": account.id,
                "type": type(account).__name__,
                "status": account.status.value,
                "balance": account.balance,
                "currency": self._currency_code(account.currency),
                "balance_rub": round(self._to_rubles(account.balance, account.currency), 2),
            }
            for account in client.accounts
        ]
        client_transactions = [
            transaction for transaction in transactions
            if transaction.sender.client.id == client.id
            or transaction.recipient.client.id == client.id
        ]
        risk_profile = Counter(
            transaction.risk_level or RiskLevels.low.value
            for transaction in client_transactions
        )
        return {
            "report_type": "client",
            "generated_at": datetime.now(),
            "client": {
                "id": client.id,
                "name": f"{client.name} {client.surname}",
                "status": client.status.value,
            },
            "accounts": accounts,
            "total_balance_rub": round(sum(account["balance_rub"] for account in accounts), 2),
            "transaction_statistics": dict(Counter(
                transaction.status.value for transaction in client_transactions
            )),
            "risk_profile": dict(risk_profile),
            "transactions": [self._transaction_info(tx) for tx in client_transactions],
        }

    def build_bank_report(self, bank, processor):
        transactions = processor.transactions
        status_stats = dict(Counter(transaction.status.value for transaction in transactions))
        risk_stats = dict(Counter(
            transaction.risk_level or RiskLevels.low.value for transaction in transactions
        ))
        ranking = []
        for client in bank.clients:
            balance_rub = sum(
                self._to_rubles(account.balance, account.currency)
                for account in client.accounts
            )
            ranking.append({
                "client_id": client.id,
                "client": f"{client.name} {client.surname}",
                "balance_rub": round(balance_rub, 2),
            })
        ranking.sort(key=lambda item: item["balance_rub"], reverse=True)

        error_stats = Counter(error["error"] for error in processor.errors)
        audit_stats = Counter(entry["level"] for entry in processor.audit_log.entries)
        return {
            "report_type": "bank",
            "generated_at": datetime.now(),
            "clients_count": len(bank.clients),
            "accounts_count": len(bank.accounts),
            "total_balance_rub": round(sum(
                self._to_rubles(account.balance, account.currency)
                for account in bank.accounts
            ), 2),
            "top_clients": ranking[:3],
            "transaction_statistics": status_stats,
            "risk_statistics": risk_stats,
            "error_statistics": dict(error_stats),
            "audit_levels": dict(audit_stats),
            "transactions": [self._transaction_info(tx) for tx in transactions],
            "balance_history": processor.balance_history,
        }

    def build_risk_report(self, transactions, audit_log):
        suspicious = [
            transaction for transaction in transactions
            if transaction.risk_level in (RiskLevels.medium.value, RiskLevels.high.value)
        ]
        important_events = [
            entry for entry in audit_log.entries
            if entry["level"] in (AuditLevels.warning.value, AuditLevels.error.value, AuditLevels.critical.value)
        ]
        return {
            "report_type": "risk",
            "generated_at": datetime.now(),
            "suspicious_transactions_count": len(suspicious),
            "risk_statistics": dict(Counter(tx.risk_level for tx in suspicious)),
            "suspicious_transactions": [self._transaction_info(tx) for tx in suspicious],
            "important_audit_events": important_events,
        }

    def build_text_report(self, report):
        lines = []

        def add_lines(value, name="", indent=0):
            prefix = " " * indent
            if isinstance(value, dict):
                if name:
                    lines.append(f"{prefix}{name}:")
                for key, item in value.items():
                    add_lines(item, key, indent + (2 if name else 0))
            elif isinstance(value, list):
                lines.append(f"{prefix}{name}:")
                for index, item in enumerate(value, start=1):
                    add_lines(item, f"[{index}]", indent + 2)
            else:
                lines.append(f"{prefix}{name}: {value}")

        add_lines(report)
        return "\n".join(lines)

    def export_to_json(self, report, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as file:
            json.dump(report, file, ensure_ascii=False, indent=2, default=self._json_default)
        return path

    def _json_default(self, value):
        if hasattr(value, "value"):
            return value.value
        if isinstance(value, datetime):
            return value.isoformat()
        return str(value)

    def export_to_csv(self, report, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        transactions = report.get("transactions") if isinstance(report, dict) else None
        if isinstance(transactions, list) and transactions and all(
            isinstance(transaction, dict) for transaction in transactions
        ):
            fieldnames = list(dict.fromkeys(
                field for transaction in transactions for field in transaction
            ))
            with path.open("w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=fieldnames)
                writer.writeheader()
                for transaction in transactions:
                    writer.writerow({
                        field: self._csv_value(transaction.get(field, ""))
                        for field in fieldnames
                    })
            return path

        rows = []

        def add_rows(value, field=""):
            if isinstance(value, dict):
                for key, item in value.items():
                    add_rows(item, f"{field}.{key}" if field else key)
            elif isinstance(value, list):
                for index, item in enumerate(value):
                    add_rows(item, f"{field}[{index}]")
            else:
                rows.append((field, self._csv_value(value)))

        add_rows(report)
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(("field", "value"))
            writer.writerows(rows)
        return path

    def _csv_value(self, value):
        if isinstance(value, datetime):
            return value.isoformat()
        if hasattr(value, "value"):
            return value.value
        if isinstance(value, (dict, list)):
            return json.dumps(value, ensure_ascii=False, default=self._json_default)
        return value

    def save_charts(self, bank_report, directory):
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
        except ImportError as error:
            raise RuntimeError("Для построения графиков установи matplotlib из requirements.txt") from error

        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        output_paths = []

        transaction_stats = bank_report.get("transaction_statistics", {})
        statuses = list(transaction_stats)
        counts = [transaction_stats[status] for status in statuses]
        figure, axis = plt.subplots()
        if statuses:
            axis.pie(counts, labels=statuses, autopct="%1.0f%%")
        else:
            axis.text(0.5, 0.5, "No transactions", ha="center", va="center")
        axis.set_title("Transactions by status")
        path = directory / "transaction_statuses.png"
        figure.savefig(path, bbox_inches="tight")
        plt.close(figure)
        output_paths.append(path)

        top_clients = bank_report.get("top_clients", [])
        figure, axis = plt.subplots()
        axis.bar(
            [client["client"] for client in top_clients],
            [client["balance_rub"] for client in top_clients],
        )
        axis.set_title("Top clients by balance")
        axis.set_ylabel("Balance in RUB")
        axis.tick_params(axis="x", rotation=20)
        path = directory / "top_clients.png"
        figure.savefig(path, bbox_inches="tight")
        plt.close(figure)
        output_paths.append(path)

        history = bank_report.get("balance_history", [])
        figure, axis = plt.subplots()
        if history and "bank_balance_rub" in history[0]:
            axis.plot(
                [entry["time"] for entry in history],
                [entry["bank_balance_rub"] for entry in history],
            )
        else:
            axis.text(0.5, 0.5, "No balance history", ha="center", va="center")
        axis.set_title("Bank balance movement")
        axis.set_ylabel("Balance in RUB")
        figure.autofmt_xdate()
        path = directory / "balance_history.png"
        figure.savefig(path, bbox_inches="tight")
        plt.close(figure)
        output_paths.append(path)
        return output_paths
