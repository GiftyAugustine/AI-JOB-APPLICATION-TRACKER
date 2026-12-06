"""
Your skills profile: the list of skills the app compares job postings against.
"""
from fastapi import APIRouter, Depends
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import User, UserSkill
from app.schemas import SkillsRead, SkillsUpdate
from app.skills import dedupe_skills

router = APIRouter(prefix="/profile", tags=["profile"])


def _load_skills(user: User, db: Session) -> list[str]:
    return list(
        db.scalars(
            select(UserSkill.name).where(UserSkill.user_id == user.id).order_by(UserSkill.id)
        ).all()
    )


@router.get("/skills", response_model=SkillsRead)
def read_skills(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> SkillsRead:
    return SkillsRead(skills=_load_skills(user, db))


@router.put("/skills", response_model=SkillsRead)
def replace_skills(
    body: SkillsUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SkillsRead:
    """PUT = replace the whole list. Simpler for the front-end than separate
    add/remove endpoints: it just sends the list as it looks on screen."""
    # 1. Delete the old list. delete(...) runs one SQL DELETE statement
    #    straight away, instead of loading every row first.
    db.execute(delete(UserSkill).where(UserSkill.user_id == user.id))
    # 2. Insert the new list, without duplicates ("Python" + "python" = one).
    for name in dedupe_skills(body.skills):
        db.add(UserSkill(user_id=user.id, name=name))
    # 3. Both steps are committed together in ONE transaction: if anything
    #    fails, the old list stays. You never end up with half a list.
    db.commit()
    return SkillsRead(skills=_load_skills(user, db))
