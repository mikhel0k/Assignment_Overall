from enum import Enum


class TransactionStatuses(Enum):
    created = "created"
    queued = "queued"
    processing = "processing"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"
    blocked = "blocked"
