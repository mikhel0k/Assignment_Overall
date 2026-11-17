from abc import abstractmethod, ABC

from enums.account_statuses import AccountStatuses
from models.client import Client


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