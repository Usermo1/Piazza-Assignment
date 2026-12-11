from datetime import datetime, timezone

from sqlalchemy.orm import Session

import models

def get_most_active_post(db: Session, topic: str, now: datetime):
    posts = (
        db.query(models.Post)
        .join(
            models.posts_topics,
            models.Post.id == models.posts_topics.c.post_id
        )
        .join(
            models.Topic,
            models.Topic.id == models.posts_topics.c.topic_id
        )
        .filter(models.Topic.name == topic)
        .all()
    )

    live_posts = []

    for post in posts:
        expiry = post.expires_at

        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)

        if expiry > now:
            live_posts.append(post)

    if not live_posts:
        return None

    activity_scores = {}

    for post in live_posts:
        activity = (
            db.query(models.Reaction)
            .filter(models.Reaction.post_id == post.id)
            .count()
        )
        activity_scores[post.id] = activity

    def ranking_key(post):
        return (
            activity_scores[post.id],
            post.created_at,
            -post.id
        )

    ranked_posts = sorted(
        live_posts,
        key=ranking_key,
        reverse=True
    )

    return ranked_posts[0]