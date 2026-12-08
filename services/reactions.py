from sqlalchemy.orm import Session

import models

def apply_reaction(
    db: Session,
    post_id: int,
    user_id: int,
    reaction: str
):
    existing_reaction = (
        db.query(models.Reaction)
        .filter(
            models.Reaction.post_id == post_id,
            models.Reaction.user_id == user_id
        )
        .first()
    )

    if existing_reaction is None:
        new_reaction = models.Reaction(
            post_id=post_id,
            user_id=user_id,
            reaction=reaction
        )
        db.add(new_reaction)

    elif existing_reaction.reaction != reaction:
        existing_reaction.reaction = reaction

    db.flush()

    likes = (
        db.query(models.Reaction)
        .filter(
            models.Reaction.post_id == post_id,
            models.Reaction.reaction == "like"
        )
        .count()
    )

    dislikes = (
        db.query(models.Reaction)
        .filter(
            models.Reaction.post_id == post_id,
            models.Reaction.reaction == "dislike"
        )
        .count()
    )

    return {
        "likes": likes,
        "dislikes": dislikes
    }