from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import models
import schemas
from database import get_db
from security import get_current_user
from services.ranking import get_most_active_post
from routers.posts import _posts_public

router = APIRouter()

@router.get("/{topic}/most-active", response_model=list[schemas.PostPublic])
def most_active_post(
    topic: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    valid_topics = ["Politics", "Health", "Sport", "Tech"]

    if topic not in valid_topics:
        raise HTTPException(
            status_code=422,
            detail="Invalid topic"
        )

    post = get_most_active_post(
        db=db,
        topic=topic,
        now=datetime.now(timezone.utc)
    )

    if post is None:
        return []

    return _posts_public(db, [post])