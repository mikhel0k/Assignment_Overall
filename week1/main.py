from enums import AccountCurrency
from errors.account_errors import AccountFrozenError
from errors.client_errors import AuthorizationError, FreezeAccount
from models.bank import Bank
from models.client import Client
from models.savings_account import SavingsAccount
from models.premium_account import PremiumAccount
from models.investment_account import InvestmentAccount

bank = Bank()
client = Client("Lev", "Mikhel", "levmihel150@gmail.com", "89504078864", "Qwerty123", "1111 222222", 20)
bank.add_client(client)

print("\n--- SavingsAccount ---")
savings_account = bank.open_account(
    client, SavingsAccount,
    currency=AccountCurrency.RUB,
    min_balance=100, monthly_yield_rate=0.05,
)
savings_account.deposit(10_000)
savings_account.apply_monthly_interest()
savings_account.withdraw(1_000)
savings_account.get_account_info()


print("\n--- PremiumAccount ---")
premium_account = bank.open_account(client, PremiumAccount, currency=AccountCurrency.RUB)
premium_account.deposit(1_000)
premium_account.withdraw(1_001)  # баланс станет -2 с учётом комиссии 1
premium_account.get_account_info()


print("\n--- InvestmentAccount ---")
investment_account = bank.open_account(client, InvestmentAccount, currency=AccountCurrency.RUB)
investment_account.deposit(5_000)
investment_account.invest(2_000, "stocks")
investment_account.invest(1_000, "bonds")
investment_account.bring_out(500, "bonds")
investment_account.get_account_info()


print("\n--- Управление счетом через Bank ---")
bank.freeze_account(savings_account)
try:
    savings_account.deposit(100)
except AccountFrozenError:
    print("Замороженный счёт отклонил пополнение")
bank.unfreeze_account(savings_account)
print("Счетов клиента:", len(bank.search_accounts(client)))
print("Общий баланс клиента:", bank.get_total_balance(client))
print("Рейтинг клиентов:", bank.get_clients_ranking())


print("\n--- Блокировка после неверных паролей ---")
login_client = Client("Demo", "Login", "login@example.com", "+70000000004", "demo-password", "passport-4", 20)
bank.add_client(login_client)
for attempt in range(1, 4):
    try:
        bank.authenticate_client(login_client, "wrong-password")
    except AuthorizationError:
        print(f"Неверный пароль: попытка {attempt}")
    except FreezeAccount:
        print("Клиент заблокирован после трёх неверных попыток")
