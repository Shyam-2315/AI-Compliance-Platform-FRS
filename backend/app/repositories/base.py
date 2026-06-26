from typing import Any, Generic, TypeVar

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.core.database import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    model: type[ModelT]

    def __init__(self, db: Session):
        self.db = db

    def get(self, item_id: int, organization_id: int | None = None) -> ModelT | None:
        statement = select(self.model).where(self.model.id == item_id)
        if organization_id is not None and hasattr(self.model, "organization_id"):
            statement = statement.where(self.model.organization_id == organization_id)
        return self.db.scalar(statement)

    def list(
        self,
        organization_id: int | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[ModelT]:
        statement: Select[Any] = select(self.model).offset(skip).limit(limit)
        if organization_id is not None and hasattr(self.model, "organization_id"):
            statement = statement.where(self.model.organization_id == organization_id)
        return list(self.db.scalars(statement).all())

    def create(self, data: dict[str, Any]) -> ModelT:
        item = self.model(**data)
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item

    def update(self, item: ModelT, data: dict[str, Any]) -> ModelT:
        for key, value in data.items():
            setattr(item, key, value)
        self.db.commit()
        self.db.refresh(item)
        return item

    def delete(self, item: ModelT) -> None:
        self.db.delete(item)
        self.db.commit()
