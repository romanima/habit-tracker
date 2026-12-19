import datetime
from typing import Optional

from pydantic import BaseModel


class UserCreateSchema(BaseModel):
    """Данные для регистрации."""
    username: str
    telegram_id: int
    password: str


class UserSchema(BaseModel):
    """Пользователь, возвращаемый в ответах API."""
    id: int
    telegram_id: int
    name: str
    created_at: datetime.datetime

    class Config:
        from_attributes = True  # для Pydantic v2; на v1 замените на orm_mode = True


class TokenSchema(BaseModel):
    """Ответ с JWT-токеном после авторизации."""
    access_token: str
    token_type: str = "bearer"


class HabitCreateSchema(BaseModel):
    """Данные для создания привычки."""
    name: str
    description: str = ""
    goal: str = ""
    reminder_time: Optional[datetime.time] = None
    source_habit_id: Optional[int] = None
    active_date: datetime.date


class HabitSchema(BaseModel):
    """Привычка в ответах API."""
    id: int
    user_id: int
    name: str
    description: str
    goal: str
    reminder_time: Optional[datetime.time] = None
    source_habit_id: Optional[int] = None
    active_date: datetime.date
    is_archived: bool
    created_at: datetime.datetime

    class Config:
        from_attributes = True

class CompletionCreateSchema(BaseModel):
    """Отметка выполнения за конкретный день."""
    date: datetime.date
    is_completed: bool = True


class HabitUpdateSchema(BaseModel):
    """Частичное обновление привычки."""
    name: Optional[str] = None
    description: Optional[str] = None
    goal: Optional[str] = None
    reminder_time: Optional[datetime.time] = None
