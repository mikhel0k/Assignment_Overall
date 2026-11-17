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
