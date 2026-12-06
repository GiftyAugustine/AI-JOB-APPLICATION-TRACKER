"""
CRUD endpoints for job applications: Create, Read, Update, Delete.

THE MOST IMPORTANT RULE IN THIS FILE:
every query filters by the logged-in user (Application.user_id == user.id).
That is what stops user A from reading or changing user B's applications.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import Application, ApplicationStatus, User
from app.schemas import (
    ApplicationCreate,
    ApplicationRead,
    ApplicationStats,
    ApplicationUpdate,
)

# dependencies=[...] on the router: EVERY endpoint below requires login.
# (Each endpoint still asks for `user` itself, because it needs the user object.)
router = APIRouter(
    prefix="/applications",
    tags=["applications"],
    dependencies=[Depends(get_current_user)],
)


def get_own_application(application_id: int, user: User, db: Session) -> Application:
    """Fetch one application, but ONLY if it belongs to this user.

    Why 404 and not 403 ("forbidden") for someone else's application?
    403 would confirm "this id exists, it's just not yours", which leaks
    information. 404 says the same thing whether it's someone else's or
    doesn't exist at all.
    """
    application = db.scalar(
        select(Application).where(
            Application.id == application_id,
            Application.user_id == user.id,  # <- the ownership check
        )
    )
    if application is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Application not found")
    return application


@router.post("", response_model=ApplicationRead, status_code=status.HTTP_201_CREATED)
def create_application(
    application_in: ApplicationCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Application:
    # model_dump() turns the Pydantic object into a dict; ** unpacks it into
    # keyword arguments: Application(company=..., role_title=..., ...).
    # user_id comes from the TOKEN, not from the request.
    application = Application(**application_in.model_dump(), user_id=user.id)
    db.add(application)
    db.commit()
    db.refresh(application)
    return application


@router.get("", response_model=list[ApplicationRead])
def list_applications(
    # A query parameter: GET /applications?status=interview
    # Optional: without it, all of the user's applications are returned.
    # The Python name is status_filter because "status" is already the
    # imported fastapi.status module; alias="status" keeps the URL short.
    status_filter: ApplicationStatus | None = Query(default=None, alias="status"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Application]:
    query = select(Application).where(Application.user_id == user.id)
    if status_filter is not None:
        query = query.where(Application.status == status_filter)
    # Newest first. (id grows with every insert, so it's a reliable order.)
    query = query.order_by(Application.id.desc())
    # .scalars() = give me Application objects (not raw rows); .all() = as a list
    return list(db.scalars(query).all())


# IMPORTANT: /stats must be defined BEFORE /{application_id}.
# FastAPI checks routes top to bottom. Otherwise "/applications/stats" would
# match /{application_id} first, and "stats" isn't an integer -> 422 error.
@router.get("/stats", response_model=ApplicationStats)
def application_stats(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApplicationStats:
    # SQL: SELECT status, COUNT(*) FROM applications
    #      WHERE user_id = :id GROUP BY status
    # The DATABASE does the counting. Much faster than loading every row into
    # Python and counting there, once there are thousands of rows.
    rows = db.execute(
        select(Application.status, func.count())
        .where(Application.user_id == user.id)
        .group_by(Application.status)
    ).all()

    # Start every status at 0, so the dashboard always gets all five keys,
    # even for statuses with no applications yet.
    by_status = {s: 0 for s in ApplicationStatus}
    for row_status, count in rows:
        by_status[row_status] = count
    return ApplicationStats(total=sum(by_status.values()), by_status=by_status)


@router.get("/{application_id}", response_model=ApplicationRead)
def read_application(
    application_id: int,  # from the URL path; FastAPI checks it is an integer
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Application:
    return get_own_application(application_id, user, db)


@router.patch("/{application_id}", response_model=ApplicationRead)
def update_application(
    application_id: int,
    changes: ApplicationUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Application:
    application = get_own_application(application_id, user, db)

    # exclude_unset=True: only the fields the client actually SENT.
    # {"status": "interview"} -> {"status": "interview"}, nothing else.
    # Without it, every field not sent would be overwritten with None.
    for field, value in changes.model_dump(exclude_unset=True).items():
        setattr(application, field, value)  # same as application.status = value

    db.commit()
    db.refresh(application)
    return application


@router.delete("/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_application(
    application_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    application = get_own_application(application_id, user, db)
    db.delete(application)
    db.commit()
    # 204 No Content = "done, nothing to send back"
    return Response(status_code=status.HTTP_204_NO_CONTENT)
