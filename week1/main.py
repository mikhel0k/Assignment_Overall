from errors import *
from enums import *
from models import BankAccount
from models.savings_account import SavingsAccount
from models.premium_account import PremiumAccount
from models.investment_account import InvestmentAccount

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


print("\n--- SavingsAccount ---")
savings_account = SavingsAccount(
    "Test", "Savings", "savings@example.com", "+70000000001",
    "password", "passport-1", AccountCurrency.RUB,
    min_balance=100, monthly_yield_rate=0.05,
)
savings_account.deposit(10_000)
savings_account.apply_monthly_interest()
savings_account.withdraw(1_000)
savings_account.get_account_info()


print("\n--- PremiumAccount ---")
premium_account = PremiumAccount(
    "Test", "Premium", "premium@example.com", "+70000000002",
    "password", "passport-2", AccountCurrency.RUB,
)
premium_account.deposit(1_000)
premium_account.withdraw(1_001)  # баланс станет -2 с учётом комиссии 1
premium_account.get_account_info()


print("\n--- InvestmentAccount ---")
investment_account = InvestmentAccount(
    "Test", "Investor", "investor@example.com", "+70000000003",
    "password", "passport-3", AccountCurrency.RUB,
)
investment_account.deposit(5_000)
investment_account.invest(2_000, "stocks")
investment_account.invest(1_000, "bonds")
investment_account.bring_out(500, "bonds")
investment_account.get_account_info()
