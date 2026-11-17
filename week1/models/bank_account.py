from math import isfinite
from uuid import uuid4

from enums.account_currency import AccountCurrency
from enums.account_statuses import AccountStatuses
from errors.account_errors import AccountFrozenError, AccountClosedError
from errors.opperation_errors import InvalidOperationError, InsufficientFundsError
from models.abstract_account import AbstractAccount
from models.client import Client


class BankAccount(AbstractAccount):
    currency: AccountCurrency

    def __str__(self):
        return f"тип счета: {self.__class__.__name__}\n{self.client}  номер: *{self.id[-4:]}\n{self.status.value} {self.balance}({self.currency.value})"

    def __init__(self, name, surname, email, phone, password, passport, currency: AccountCurrency = AccountCurrency.USD):
        self.id = uuid4().hex[:8]
        self.client = Client(name, surname, email, phone, password, passport)
        self._balance = 0
        self.status = AccountStatuses.active
        if currency in AccountCurrency:
            self.currency = currency
        else:
            raise InvalidOperationError

    def _is_active(self):
        if self.status == AccountStatuses.frozen:
            raise AccountFrozenError
        if self.status == AccountStatuses.closed:
            raise AccountClosedError

    def _validate_bank_operation(self, amount):
        self._is_active()
        if (
            type(amount) not in (int, float)
            or amount <= 0
            or not isfinite(amount)
        ):
            raise InvalidOperationError

    def deposit(self, amount):
        self._validate_bank_operation(amount)
        self._balance += amount

    def withdraw(self, amount):
        self._validate_bank_operation(amount)
        if self.balance < amount:
            raise InsufficientFundsError
        else:
            self._balance -= amount

    def get_account_info(self):
        print(self)