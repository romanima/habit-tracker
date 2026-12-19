import datetime
from typing import Optional


from sqlalchemy import (
    BigInteger, Boolean, Date, DateTime, ForeignKey,
    Integer, String, Time, UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


def utc_now() -> datetime.datetime:
    """Возвращает текущее время в UTC с учётом часового пояса."""
    return datetime.datetime.now(tz=datetime.timezone.utc)



class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64))
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    habit_target_days: Mapped[int] = mapped_column(Integer, default=21)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=utc_now,
    )

    habits: Mapped[list["Habit"]] = relationship(back_populates="user")


class Habit(Base):
    __tablename__ = "habits"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    name: Mapped[str] = mapped_column(String(128))
    description: Mapped[str] = mapped_column(String(512), default="")
    goal: Mapped[str] = mapped_column(String(256), default="")
    reminder_time: Mapped[Optional[datetime.time]] = mapped_column(Time, nullable=True)

    source_habit_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("habits.id"), nullable=True, index=True,
    )
    active_date: Mapped[datetime.date] = mapped_column(Date)  # день, на который привычка актуальна
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=utc_now,
    )

    user: Mapped["User"] = relationship(back_populates="habits")
    completions: Mapped[list["Completion"]] = relationship(back_populates="habit")


class Completion(Base):
    __tablename__ = "completions"
    __table_args__ = (UniqueConstraint("habit_id", "completion_date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    habit_id: Mapped[int] = mapped_column(ForeignKey("habits.id"))
    completion_date: Mapped[datetime.date] = mapped_column(Date)
    is_completed: Mapped[bool] = mapped_column(Boolean)  # выполнил / не выполнил

    habit: Mapped["Habit"] = relationship(back_populates="completions")
