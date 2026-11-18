from errors import InvestmentTypeIsMissing, InvalidOperationError, InsufficientFundsError
from .bank_account import BankAccount


class InvestmentAccount(BankAccount):
    investment_portfolio: dict

    def __init__(self, name, surname, email, phone, password, passport, currency):
        super().__init__(name, surname, email, phone, password, passport, currency)
        self.investment_portfolio = {"stocks": 0., "bonds": 0., "etf": 0.}

    def __str__(self):
        return super().__str__()+f"{self.investment_portfolio}"

    def invest(self, amount, invest_type):
        if invest_type not in self.investment_portfolio.keys():
            raise InvestmentTypeIsMissing()
        self._validate_bank_operation(amount)
        if self.balance < amount:
            raise InsufficientFundsError
        super().withdraw(amount)
        try:
            self.investment_portfolio[invest_type] += amount
        except Exception:
            self.deposit(amount)
            raise InvalidOperationError

    def bring_out(self, amount, invest_type):
        if invest_type not in self.investment_portfolio.keys():
            raise InvestmentTypeIsMissing()
        self._validate_bank_operation(amount)
        if self.investment_portfolio[invest_type] < amount:
            raise InsufficientFundsError
        self.investment_portfolio[invest_type] -= amount
        try:
            self.deposit(amount)
        except Exception:
            self.investment_portfolio[invest_type] += amount
            raise InvalidOperationError

    def project_yearly_growth(self, growth_rates):
        amount = 0
        for key, value in growth_rates.items():
            if key not in self.investment_portfolio.keys():
                raise InvestmentTypeIsMissing()
            amount += value * self.investment_portfolio[key]
        return amount

    def withdraw(self, amount):
        self._validate_bank_operation(amount)
        commission = amount * (self.COMMISSION_SIZE/100)
        if self.balance - (amount + commission) > 0:
            if amount > self.MAX_WITHDRAWAL or (self.balance + self.MAX_OVERDRAFT) < amount + commission:
                raise InsufficientFundsError
            else:
                self._balance -= amount + commission
        else:
            raise InsufficientFundsError

    def get_account_info(self):
        print(self)
        print(self.investment_portfolio)
        print(self.project_yearly_growth({"stocks": 0.10, "bonds": 0.04, "etf": 0.07}))
