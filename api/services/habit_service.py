import datetime

from sqlalchemy import or_
from sqlalchemy.orm import Session

from api.models import Completion, Habit


def get_root_habit_id(habit: Habit) -> int:
    """Возвращает id корневой записи цепочки переносов."""
    return habit.source_habit_id if habit.source_habit_id else habit.id


def count_completed_days(db: Session, habit: Habit) -> int:
    """Считает уникальные дни выполнения по всей цепочке копий привычки."""
    root_id = get_root_habit_id(habit)
    rows = (
        db.query(Completion.completion_date)
        .join(Habit, Completion.habit_id == Habit.id)
        .filter(
            Completion.is_completed.is_(True),
            or_(Habit.id == root_id, Habit.source_habit_id == root_id),
        )
        .distinct()
        .all()
    )
    return len(rows)


def transfer_habits_to_next_day(db: Session) -> int:
    """Дублирует незакреплённые привычки на завтра; закреплённые архивирует."""
    today = datetime.date.today()
    tomorrow = today + datetime.timedelta(days=1)
    transferred_count = 0

    habits_for_today = db.query(Habit).filter(Habit.active_date == today).all()
    for habit in habits_for_today:
        if count_completed_days(db, habit) >= habit.user.habit_target_days:
            habit.is_archived = True
            continue

        root_id = get_root_habit_id(habit)
        already_transferred = (
            db.query(Habit)
            .filter_by(source_habit_id=root_id, active_date=tomorrow)
            .first()
        )
        if already_transferred:
            continue

        db.add(
            Habit(
                user_id=habit.user_id,
                name=habit.name,
                description=habit.description,
                goal=habit.goal,
                reminder_time=habit.reminder_time,
                source_habit_id=root_id,
                active_date=tomorrow,
            )
        )
        transferred_count += 1

    db.commit()
    return transferred_count
