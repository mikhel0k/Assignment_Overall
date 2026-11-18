from errors import InsufficientFundsError
from .bank_account import BankAccount


class PremiumAccount(BankAccount):
    MAX_DEPOSIT = 1_000_000
    MAX_WITHDRAWAL = 500_000
    MAX_OVERDRAFT = 100_000
    COMMISSION_SIZE = 1

    def __init__(self, name, surname, email, phone, password, passport, currency):
        super().__init__(name, surname, email, phone, password, passport, currency)

    def __str__(self):
        return super().__str__()+f"{self.MAX_DEPOSIT} {self.MAX_WITHDRAWAL}, {self.MAX_OVERDRAFT} {self.COMMISSION_SIZE}"

    def withdraw(self, amount):
        self._validate_bank_operation(amount)
        commission = self.COMMISSION_SIZE
        if amount > self.MAX_WITHDRAWAL or (self.balance + self.MAX_OVERDRAFT) < amount + commission:
            raise InsufficientFundsError
        else:
            self._balance -= amount + commission

    def get_account_info(self):
        print(self)