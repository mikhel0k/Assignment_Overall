from enum import Enum


class AccountStatuses(Enum):
    active = "active"
    frozen = "frozen"
    closed = "closed"
