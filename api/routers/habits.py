import datetime
from typing import List

from api.database import get_db
from api.schemas import (
    CompletionCreateSchema, HabitCreateSchema, HabitSchema, HabitUpdateSchema,
)
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from api.dependencies import get_current_active_auth_user
from api.models import Completion, Habit, User

router = APIRouter(tags=["habits"])


@router.get("/user/me/habits", response_model=List[HabitSchema])
def get_user_habits(
        user: User = Depends(get_current_active_auth_user),
        session: Session = Depends(get_db),
):
    return user.habits


@router.post("/user/me/habits", response_model=HabitSchema, status_code=status.HTTP_201_CREATED)
def create_habit(
        new_habit: HabitCreateSchema,
        user: User = Depends(get_current_active_auth_user),
        session: Session = Depends(get_db),
):
    habit = Habit(
        user_id=user.id,
        name=new_habit.name,
        description=new_habit.description,
        goal=new_habit.goal,
        reminder_time=new_habit.reminder_time,
        source_habit_id=new_habit.source_habit_id,
        active_date=new_habit.active_date,
    )
    session.add(habit)
    session.commit()
    session.refresh(habit)
    return habit


@router.post("/user/me/habits/{habit_id}/completions")
def track_completion(
        habit_id: int,
        payload: CompletionCreateSchema,
        user: User = Depends(get_current_active_auth_user),
        session: Session = Depends(get_db),
):
    habit = session.query(Habit).filter_by(id=habit_id, user_id=user.id, is_archived=False).first()
    if not habit:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Привычка не найдена")

    completion = (
        session.query(Completion)
        .filter_by(habit_id=habit.id, completion_date=payload.date)
        .first()
    )
    if completion is None:
        completion = Completion(habit_id=habit.id, completion_date=payload.date)
        session.add(completion)
    completion.is_completed = payload.is_completed
    session.commit()
    return {
        "habit_id": habit.id,
        "date": payload.date.isoformat(),
        "is_completed": completion.is_completed,
    }


@router.get("/user/me/habits/stats")
def get_habits_stats(
        user: User = Depends(get_current_active_auth_user),
        session: Session = Depends(get_db),
):
    today = datetime.date.today()
    month_ago = today - datetime.timedelta(days=29)
    result = []
    for habit in user.habits:
        if habit.is_archived:
            continue
        dates = {
            c.completion_date
            for c in session.query(Completion)
            .filter(Completion.habit_id == habit.id, Completion.is_completed.is_(True))
        }
        recent = sum(1 for d in dates if month_ago <= d <= today)
        streak, cursor = 0, today
        while cursor in dates:
            streak += 1
            cursor -= datetime.timedelta(days=1)
        result.append({
            "habit_id": habit.id,
            "name": habit.name,
            "completed_last_30": recent,
            "total_completed": len(dates),
            "streak": streak,
        })
    return result


@router.patch("/user/me/habits/{habit_id}", response_model=HabitSchema)
def update_habit(
        habit_id: int,
        data: HabitUpdateSchema,
        user: User = Depends(get_current_active_auth_user),
        session: Session = Depends(get_db),
):
    habit = session.query(Habit).filter_by(id=habit_id, user_id=user.id).first()
    if not habit:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Привычка не найдена")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(habit, field, value)
    session.commit()
    session.refresh(habit)
    return habit
