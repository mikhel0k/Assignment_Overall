from uuid import uuid4

from enums import ClientStatuses


class Client:
    def __init__(self, name, surname, email, phone, password, passport, age):
        self.id = uuid4().hex[:8]
        self.name = name
        self.surname = surname
        self.email = email
        self.phone = phone
        self.password = password
        self.passport = passport
        self.accounts = []
        self.status = ClientStatuses.active
        self.age = age
        self.tries = 0

    def __str__(self):
        return f"{self.name} {self.surname}\nпочта: {self.email} - телефон: {self.phone}"

    def add_account(self, account):
        self.accounts.append(account)

    def is_valid_client(self):
        if self.age >= 18 and self.status == ClientStatuses.active:
            return True
        else:
            return False
