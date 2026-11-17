from abc import ABC, abstractmethod
from enum import Enum
from math import isfinite
from uuid import uuid4

class AccountStatuses(Enum):
    active = "active"
    frozen = "frozen"
    closed = "closed"


class AccountCurrency(Enum):
    USD = "USD"
    EUR = "EUR"
    RUB = "RUB"
    KZT = "KZT"
    CNY = "CNY"


class AccountFrozenError(Exception):
    pass

class AccountClosedError(Exception):
    pass

class InvalidOperationError(Exception):
    pass

class InsufficientFundsError(Exception):
    pass


class Client:
    name: str = ""
    surname: str = ""
    email: str = ""
    phone: str = ""
    password: str = ""
    passport: str = ""

    def __init__(self, name, surname, email, phone, password, passport):
        self.name = name
        self.surname = surname
        self.email = email
        self.phone = phone
        self.password = password
        self.passport = passport

    def __str__(self):
        return f"{self.name} {self.surname}\nпочта: {self.email} - телефон: {self.phone}"


class AbstractAccount(ABC):
    id: str
    client: Client
    _balance: float
    status: AccountStatuses = AccountStatuses.active

    @property
    def balance(self):
        return self._balance

    @abstractmethod
    def deposit(self, amount):
        pass

    @abstractmethod
    def withdraw(self, amount):
        pass

    @abstractmethod
    def get_account_info(self):
        pass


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


account = BankAccount("Lev", "Mikhel", "levmihel150@gmail.com", "89504078864", "Qwerty123", "1111 222222")
account.deposit(10)
account.get_account_info()
account.withdraw(6)
account.get_account_info()

try:
    account.withdraw(5)
except InsufficientFundsError:
    print("Операция запрещена: недостаточно средств")

account.status = AccountStatuses.frozen
try:
    account.deposit(100)
except AccountFrozenError:
    print("Операция запрещена: счёт заморожен")

account.status = AccountStatuses.closed
try:
    account.deposit(100)
except AccountClosedError:
    print("Операция запрещена: счёт закрыт")
