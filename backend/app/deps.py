"""
Reusable FastAPI dependencies.

get_current_user is the "lock" we put on any endpoint that needs login:
    def my_endpoint(user: User = Depends(get_current_user)): ...
FastAPI runs it before the endpoint. If the token is missing or invalid, the
request stops with 401 and the endpoint code never runs.
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User
from app.security import decode_access_token

# OAuth2PasswordBearer reads the "Authorization: Bearer <token>" header.
# If the header is missing it answers 401 by itself.
# tokenUrl tells the /docs page where to log in, which makes the green
# "Authorize" button work.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    # One error for every failure: we don't tell an attacker WHY it failed.
    # The WWW-Authenticate header is what the HTTP standard expects with a 401.
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    user_id = decode_access_token(token)
    if user_id is None or not user_id.isdigit():
        raise credentials_error

    # db.get = fetch by primary key. The user might have been deleted after
    # the token was issued, so we still check they exist.
    user = db.get(User, int(user_id))
    if user is None:
        raise credentials_error
    return user
