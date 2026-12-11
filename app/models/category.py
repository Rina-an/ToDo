from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Category(Base):
    __tablename__ = "categories"
    __table_args__ = (UniqueConstraint("owner_id",
                                       "name",
                                       name="uq_category_owner_name"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60))
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id",
                                                     ondelete="CASCADE"
                                                     ), index=True)
    owner = relationship("User", back_populates="categories")
    tasks = relationship("Task", back_populates="category")
