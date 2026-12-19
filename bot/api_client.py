import requests

from bot.config import TELEGRAM_API_BASE_URL

_access_tokens: dict[int, str] = {}


class TokenExpiredError(Exception):
    """Токен доступа истёк, нужен новый."""


class InvalidCredentialsError(Exception):
    """Неверный пароль при входе."""


def register_user(telegram_id: int, username: str, password: str) -> str:
    response = requests.post(
        f"{TELEGRAM_API_BASE_URL}/auth/register",
        json={"telegram_id": telegram_id, "username": username, "password": password},
        timeout=10,
    )
    if response.status_code == 409:  # пользователь уже есть — пробуем войти
        return issue_token(telegram_id, username, password)
    response.raise_for_status()
    access_token = response.json()["access_token"]
    _access_tokens[telegram_id] = access_token
    return access_token


def issue_token(telegram_id: int, username: str, password: str) -> str:
    response = requests.post(
        f"{TELEGRAM_API_BASE_URL}/auth/token",
        data={"username": username, "password": password},
        timeout=10,
    )
    if response.status_code == 401:
        raise InvalidCredentialsError()
    response.raise_for_status()
    access_token = response.json()["access_token"]
    _access_tokens[telegram_id] = access_token
    return access_token
import datetime


def _auth_headers(telegram_id):
    token = _access_tokens.get(telegram_id)
    if not token:
        raise TokenExpiredError()
    return {"Authorization": f"Bearer {token}"}


def create_habit(telegram_id, name, description, goal, reminder_time):
    response = requests.post(
        f"{TELEGRAM_API_BASE_URL}/user/me/habits",
        headers=_auth_headers(telegram_id),
        json={
            "name": name,
            "description": description,
            "goal": goal,
            "reminder_time": reminder_time,
            "active_date": datetime.date.today().isoformat(),
        },
        timeout=10,
    )
    if response.status_code == 401:
        raise TokenExpiredError()
    response.raise_for_status()
    return response.json()


def get_habits(telegram_id):
    response = requests.get(
        f"{TELEGRAM_API_BASE_URL}/user/me/habits",
        headers=_auth_headers(telegram_id),
        timeout=10,
    )
    if response.status_code == 401:
        raise TokenExpiredError()
    response.raise_for_status()
    return response.json()

def track_completion(telegram_id, habit_id, is_completed=True, day=None):
    response = requests.post(
        f"{TELEGRAM_API_BASE_URL}/user/me/habits/{habit_id}/completions",
        headers=_auth_headers(telegram_id),
        json={
            "date": day or datetime.date.today().isoformat(),
            "is_completed": is_completed,
        },
        timeout=10,
    )
    if response.status_code == 401:
        raise TokenExpiredError()
    response.raise_for_status()
    return response.json()


def get_stats(telegram_id):
    response = requests.get(
        f"{TELEGRAM_API_BASE_URL}/user/me/habits/stats",
        headers=_auth_headers(telegram_id),
        timeout=10,
    )
    if response.status_code == 401:
        raise TokenExpiredError()
    response.raise_for_status()
    return response.json()


def update_habit(telegram_id, habit_id, **fields):
    response = requests.patch(
        f"{TELEGRAM_API_BASE_URL}/user/me/habits/{habit_id}",
        headers=_auth_headers(telegram_id),
        json=fields,
        timeout=10,
    )
    if response.status_code == 401:
        raise TokenExpiredError()
    response.raise_for_status()
    return response.json()
