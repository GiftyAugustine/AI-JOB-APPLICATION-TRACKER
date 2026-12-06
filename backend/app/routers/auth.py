"""
Authentication endpoints: register, login, and "who am I".

An APIRouter is a group of related endpoints. main.py plugs it into the app.
This keeps main.py small as the project grows (applications router next).
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import Token, UserCreate, UserRead
from app.security import create_access_token, hash_password, verify_password

# prefix: every path below starts with /auth. tags: groups them on the /docs page.
router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserRead,  # filter the output through UserRead (no password!)
    status_code=status.HTTP_201_CREATED,  # 201 = "a new resource was created"
    responses={409: {"description": "Email already registered"}},
)
def register(user_in: UserCreate, db: Session = Depends(get_db)) -> User:
    # FastAPI has already validated the JSON body against UserCreate.
    # Lower-case the email so "Gifty@Mail.de" and "gifty@mail.de" are one account.
    email = user_in.email.lower()

    # select(User).where(...) builds: SELECT * FROM users WHERE email = :email
    # db.scalar returns the first result, or None.
    if db.scalar(select(User).where(User.email == email)) is not None:
        # 409 Conflict: the request is valid, but clashes with existing data.
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Email already registered")

    user = User(email=email, hashed_password=hash_password(user_in.password))
    db.add(user)      # stage the new row
    db.commit()       # write it to the database for real
    db.refresh(user)  # reload it, to get the id and created_at the DB generated
    return user


@router.post(
    "/login",
    response_model=Token,
    responses={401: {"description": "Incorrect email or password"}},
)
def login(
    # OAuth2PasswordRequestForm reads FORM fields "username" and "password"
    # (not JSON). That is what the OAuth2 standard and the /docs "Authorize"
    # button send. Our "username" is the email.
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> Token:
    user = db.scalar(select(User).where(User.email == form.username.lower()))

    # Same message whether the email is unknown or the password is wrong.
    # Different messages would let an attacker find out which emails have accounts.
    if user is None or not verify_password(form.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return Token(access_token=create_access_token(str(user.id)))


@router.get("/me", response_model=UserRead)
def read_me(current_user: User = Depends(get_current_user)) -> User:
    """Return the logged-in user. The first protected endpoint:
    without a valid token, get_current_user stops the request with 401."""
    return current_user
