from __future__ import annotations

from enum import StrEnum


class Permission(StrEnum):
    VIEW = "portal:view"
    ENTER_DATA = "statistics:write"
    REVIEW_DATA = "statistics:review"
    EXPORT_REPORTS = "reports:export"
    MANAGE_IMPORTS = "imports:manage"
    MANAGE_CYCLES = "cycles:manage"
    MANAGE_USERS = "users:manage"


ROLE_PERMISSIONS: dict[str, set[Permission]] = {
    "ADMIN": set(Permission),
    "DATA_ENTRY_OFFICER": {Permission.VIEW, Permission.ENTER_DATA, Permission.MANAGE_IMPORTS},
    "REVIEWER": {Permission.VIEW, Permission.REVIEW_DATA, Permission.EXPORT_REPORTS},
    "ANALYST": {Permission.VIEW, Permission.EXPORT_REPORTS},
    "VIEWER": {Permission.VIEW},
}


def permissions_for_roles(role_codes: list[str]) -> list[str]:
    permissions = {
        permission.value
        for role_code in role_codes
        for permission in ROLE_PERMISSIONS.get(role_code, set())
    }
    return sorted(permissions)
