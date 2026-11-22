from datetime import datetime, time

from enums import AccountStatuses, ClientStatuses
from errors import *
from errors.client_errors import AuthorizationError, FreezeAccount
from enums import TransactionStatuses


class Bank:
    def __init__(self):
        self.clients = []
        self.accounts = []

    def _check_time(self):
        current_time = datetime.now().time()
        if time(0, 0) <= current_time < time(5, 0):
            raise InvalidOperationError("Операции запрещены с 00:00 до 05:00")

    def add_client(self, client):
        self._check_time()
        if not client.is_valid_client():
            raise NotValidAccount
        self.clients.append(client)
        return client

    def open_account(self, client, account_class, **kwargs):
        self._check_time()
        if client not in self.clients:
            raise ClientNotRegistered
        if not client.is_valid_client():
            raise NotValidAccount
        account = account_class(client, **kwargs)
        self.accounts.append(account)
        return account

    def close_account(self, account):
        self._check_time()
        if account not in self.accounts:
            raise ClientNotRegistered
        account.change_status(AccountStatuses.closed)
        return account

    def freeze_account(self, account):
        self._check_time()
        if account not in self.accounts:
            raise ClientNotRegistered
        account.change_status(AccountStatuses.frozen)
        return account

    def unfreeze_account(self, account):
        self._check_time()
        if account not in self.accounts:
            raise ClientNotRegistered
        account.change_status(AccountStatuses.active)
        return account

    def authenticate_client(self, client, password):
        self._check_time()
        if client not in self.clients:
            raise ClientNotRegistered
        if client.status == ClientStatuses.frozen:
            raise FreezeAccount
        if client.password != password:
            client.tries += 1
            if client.tries >= 3:
                client.status = ClientStatuses.frozen
                raise FreezeAccount
            raise AuthorizationError
        return client

    def search_accounts(self, client):
        self._check_time()
        if client not in self.clients:
            raise ClientNotRegistered
        return client.accounts

    def get_total_balance(self, client):
        self._check_time()
        if client not in self.clients:
            raise ClientNotRegistered
        total_balance = 0
        for account in client.accounts:
            total_balance += account.balance
        return total_balance

    def get_clients_ranking(self):
        self._check_time()
        clients = {}
        for client in self.clients:
            clients[client.id] = self.get_total_balance(client)
        clients = sorted(clients.items(), key=lambda x: x[1], reverse=True)
        return clients

    def process_transaction_queue(self, queue, processor):
        self._check_time()
        if processor.bank is not None and processor.bank is not self:
            raise InvalidOperationError("Процессор уже подключён к другому банку")
        processor.bank = self
        for transaction in queue.transactions:
            if transaction.status == TransactionStatuses.queued:
                processor.audit_log.log(
                    "info",
                    "transaction_queued",
                    f"Приоритет: {transaction.priority}",
                    transaction=transaction,
                    client=transaction.sender.client,
                )
        return processor.process_queue(queue)
