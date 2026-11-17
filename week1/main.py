from errors import *
from enums import *
from models import BankAccount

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
