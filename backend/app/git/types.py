from enum import StrEnum


class ProjectStatus(StrEnum):
    ACTIVE = "active"
    EMPTY = "empty"
    MISSING = "missing"
    INVALID = "invalid"
    UNAVAILABLE = "unavailable"
