from api.database import get_db
from api.schemas import TokenSchema, UserCreateSchema
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from api import security
from api.models import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenSchema, status_code=status.HTTP_201_CREATED)
def register_user(user_data: UserCreateSchema, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter_by(telegram_id=user_data.telegram_id).first()
    if existing_user:
        raise HTTPException(status.HTTP_409_CONFLICT, "Пользователь уже зарегистрирован")

    new_user = User(
        username=user_data.username,
        telegram_id=user_data.telegram_id,
        hashed_password=security.hash_password(user_data.password),
    )
    db.add(new_user)
    db.commit()
    return TokenSchema(access_token=security.create_access_token(new_user.telegram_id))


@router.post("/token", response_model=TokenSchema)
def issue_token(
        credentials: OAuth2PasswordRequestForm = Depends(),
        db: Session = Depends(get_db),
):
    user = db.query(User).filter_by(username=credentials.username).first()
    if not user or not security.verify_password(credentials.password, user.hashed_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Неверный логин или пароль")
    return TokenSchema(access_token=security.create_access_token(user.telegram_id))
