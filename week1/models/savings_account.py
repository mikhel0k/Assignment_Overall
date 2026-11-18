from errors import InvalidOperationError, InsufficientFundsError, ZeroPercentInterestRate
from .bank_account import BankAccount


class SavingsAccount(BankAccount):
    min_balance: float
    monthly_yield_rate: float

    def __str__(self):
        return super().__str__() +f"\nминимальный баланс: {self.min_balance} доходность: {self.monthly_yield_rate*100}%"

    def __init__(self, name, surname, email, phone, password, passport, currency, min_balance, monthly_yield_rate):
        super().__init__(name, surname, email, phone, password, passport, currency)
        if min_balance >= 0:
            self.min_balance = min_balance
        else:
            raise InvalidOperationError
        if 1 >= monthly_yield_rate >= 0:
            self.monthly_yield_rate = monthly_yield_rate
        else:
            raise InvalidOperationError

    def apply_monthly_interest(self):
        if self.monthly_yield_rate == 0:
            raise ZeroPercentInterestRate
        try:
            self.deposit(self.balance * self.monthly_yield_rate)
            return "Баланс увеличен"
        except Exception:
            raise InvalidOperationError


    def withdraw(self, amount):
        self._validate_bank_operation(amount)
        commission = amount * (self.COMMISSION_SIZE/100)
        if self.balance - (amount + commission) >= self.min_balance:
            if amount > self.MAX_WITHDRAWAL or (self.balance + self.MAX_OVERDRAFT) < amount + commission:
                raise InsufficientFundsError
            else:
                self._balance -= amount + commission
        else:
            raise InsufficientFundsError

    def get_account_info(self):
        print(self)
