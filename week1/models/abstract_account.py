from abc import abstractmethod, ABC
from uuid import uuid4

from enums.account_statuses import AccountStatuses
from models.client import Client


class AbstractAccount(ABC):
    id: str
    client: Client
    _balance: float
    status: AccountStatuses = AccountStatuses.active

    def __init__(self, name, surname, email, phone, password, passport):
        self.id = uuid4().hex[:8]
        self.client = Client(name, surname, email, phone, password, passport)
        self._balance = 0
        self.status = AccountStatuses.active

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