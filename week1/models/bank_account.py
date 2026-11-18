from datetime import datetime, time
from math import isfinite

from enums import AccountCurrency, AccountStatuses
from errors.account_errors import AccountFrozenError, AccountClosedError
from errors.opperation_errors import InvalidOperationError, InsufficientFundsError
from models.abstract_account import AbstractAccount


class BankAccount(AbstractAccount):
    currency: AccountCurrency
    MAX_DEPOSIT = 100_000
    MAX_WITHDRAWAL = 50_000
    MAX_OVERDRAFT = 0
    COMMISSION_SIZE = 3

    def __str__(self):
        return f"тип счета: {self.__class__.__name__}\n{self.client}  номер: *{self.id[-4:]}\n{self.status.value} {self.balance}({self.currency.value})"

    def __init__(self, client, currency: AccountCurrency = AccountCurrency.USD):
        super().__init__(client)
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
        current_time = datetime.now().time()
        if time(0, 0) <= current_time < time(5, 0):
            raise InvalidOperationError("Операции запрещены с 00:00 до 05:00")
        self._is_active()
        if (
            type(amount) not in (int, float)
            or amount <= 0
            or not isfinite(amount)
        ):
            raise InvalidOperationError

    def deposit(self, amount):
        self._validate_bank_operation(amount)
        if amount > self.MAX_DEPOSIT:
            raise InsufficientFundsError
        self._balance += amount

    def withdraw(self, amount):
        self._validate_bank_operation(amount)
        if amount > self.MAX_WITHDRAWAL or (self.balance + self.MAX_OVERDRAFT) < amount:
            raise InsufficientFundsError
        else:
            self._balance -= amount

    def get_account_info(self):
        print(self)

    def change_status(self, status):
        if status in AccountStatuses:
            self.status = status
        else:
            raise InvalidOperationError
