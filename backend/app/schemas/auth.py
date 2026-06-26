from app.schemas.base import ORMModel


class Token(ORMModel):
    access_token: str
    token_type: str = "bearer"


class UserRead(ORMModel):
    id: int
    organization_id: int
    email: str
    full_name: str
    is_admin: bool
    is_active: bool
