from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Permission, Role, User

RBAC_MODULES = [
    "DASHBOARD",
    "USERS",
    "ROLES",
    "ORGANIZATIONS",
    "PROVIDERS",
    "PATIENTS",
    "CLAIMS",
    "REPORTS",
    "AUDIT_LOGS",
    "MASTERS",
    "NOTIFICATIONS",
]
RBAC_ACTIONS = ["VIEW", "ADD", "EDIT", "DELETE", "ALL"]
SYSTEM_ROLES = [
    "SUPER_ADMIN",
    "ORG_ADMIN",
    "CLAIM_ANALYST",
    "QA_REVIEWER",
    "COMPLIANCE_AUDITOR",
    "VIEWER",
]
SYSTEM_ROLE_PERMISSION_CODES = {
    "SUPER_ADMIN": None,
    "ORG_ADMIN": {
        "DASHBOARD.VIEW",
        "USERS.ALL",
        "ROLES.ALL",
        "PROVIDERS.ALL",
        "PATIENTS.ALL",
        "CLAIMS.ALL",
        "REPORTS.VIEW",
        "AUDIT_LOGS.VIEW",
        "NOTIFICATIONS.VIEW",
    },
    "CLAIM_ANALYST": {
        "DASHBOARD.VIEW",
        "PROVIDERS.VIEW",
        "PATIENTS.VIEW",
        "CLAIMS.ALL",
        "REPORTS.VIEW",
        "NOTIFICATIONS.VIEW",
    },
    "QA_REVIEWER": {
        "DASHBOARD.VIEW",
        "CLAIMS.VIEW",
        "CLAIMS.EDIT",
        "REPORTS.VIEW",
        "AUDIT_LOGS.VIEW",
        "NOTIFICATIONS.VIEW",
    },
    "COMPLIANCE_AUDITOR": {
        "DASHBOARD.VIEW",
        "CLAIMS.VIEW",
        "REPORTS.VIEW",
        "AUDIT_LOGS.VIEW",
        "NOTIFICATIONS.VIEW",
    },
    "VIEWER": {
        "DASHBOARD.VIEW",
        "PROVIDERS.VIEW",
        "PATIENTS.VIEW",
        "CLAIMS.VIEW",
        "REPORTS.VIEW",
        "NOTIFICATIONS.VIEW",
    },
}


def ensure_rbac_seed_data(db: Session) -> None:
    permissions_by_code: dict[str, Permission] = {}
    for module in RBAC_MODULES:
        for action in RBAC_ACTIONS:
            code = f"{module}.{action}"
            permission = db.scalar(select(Permission).where(Permission.code == code))
            if permission is None:
                permission = Permission(module=module, action=action, code=code)
                db.add(permission)
                db.flush()
            permissions_by_code[code] = permission

    all_permissions = list(permissions_by_code.values())
    for role_name in SYSTEM_ROLES:
        role = db.scalar(
            select(Role).where(Role.organization_id.is_(None), Role.name == role_name)
        )
        if role is None:
            role = Role(
                organization_id=None,
                name=role_name,
                description=f"System role: {role_name.replace('_', ' ').title()}",
                status="ACTIVE",
                is_system_role=True,
            )
            db.add(role)
            db.flush()

        permission_codes = SYSTEM_ROLE_PERMISSION_CODES[role_name]
        if permission_codes is None:
            role.permissions = all_permissions
            continue

        role.permissions = [permissions_by_code[code] for code in sorted(permission_codes)]


def user_role_name(user: User) -> str:
    return user.assigned_role.name if user.assigned_role else user.role


def user_has_permission(user: User, module: str, action: str) -> bool:
    role = user.assigned_role
    role_name = user_role_name(user)
    if role_name == "SUPER_ADMIN":
        return True
    if role is None or role.status != "ACTIVE":
        return False
    module = module.upper()
    action = action.upper()
    return any(
        permission.module == module and permission.action in {action, "ALL"}
        for permission in role.permissions
    )


def get_role_with_permissions(db: Session, role_id: int) -> Role | None:
    return db.scalar(
        select(Role)
        .options(selectinload(Role.permissions))
        .where(Role.id == role_id)
    )
