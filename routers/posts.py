from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import models
import schemas
from database import get_db
from security import get_current_user
from services.reactions import apply_reaction

router = APIRouter()

def to_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)

def is_post_expired(post: models.Post) -> bool:
    expiry = to_utc(post.expires_at)

    return expiry <= datetime.now(timezone.utc)

def _post_public(
    db: Session,
    post: models.Post,
    topics: list[schemas.TopicPublic]
) -> schemas.PostPublic:

    likes = (
        db.query(models.Reaction)
        .filter(
            models.Reaction.post_id == post.id,
            models.Reaction.reaction == "like"
        )
        .count()
    )

    dislikes = (
        db.query(models.Reaction)
        .filter(
            models.Reaction.post_id == post.id,
            models.Reaction.reaction == "dislike"
        )
        .count()
    )

    comments = (
        db.query(models.Comment)
        .filter(models.Comment.post_id == post.id)
        .order_by(models.Comment.created_at.asc())
        .all()
    )

    return schemas.PostPublic(
        id=post.id,
        author_id=post.author_id,
        title=post.title,
        body=post.body,
        created_at=to_utc(post.created_at),
        expires_at=to_utc(post.expires_at),
        status="Expired" if is_post_expired(post) else "Live",
        topics=topics,
        reactions=schemas.ReactionCounts(
            likes=likes,
            dislikes=dislikes
        ),
        comments=[_comment_public(comment) for comment in comments]
    )

def _comment_public(comment: models.Comment) -> schemas.CommentPublic:
    return schemas.CommentPublic(
        id=comment.id,
        post_id=comment.post_id,
        user=comment.user,
        body=comment.body,
        created_at=to_utc(comment.created_at)
    )


def _posts_public(
    db: Session,
    posts: list[models.Post]
) -> list[schemas.PostPublic]:

    if not posts:
        return []

    topics_by_post = {post.id: [] for post in posts}

    topic_rows = (
        db.query(models.posts_topics.c.post_id, models.Topic)
        .join(models.Topic, models.Topic.id == models.posts_topics.c.topic_id)
        .filter(models.posts_topics.c.post_id.in_(topics_by_post))
        .all()
    )

    for post_id, topic in topic_rows:
        topics_by_post[post_id].append(
            schemas.TopicPublic(id=topic.id, name=topic.name)
        )

    return [
        _post_public(db, post, topics_by_post[post.id])
        for post in posts
    ]

@router.post("/", response_model=schemas.PostPublic, status_code=201)
def create_post(post: schemas.PostCreate, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):

    if not post.title.strip():
        raise HTTPException(
            status_code=422,
            detail="Title cannot be empty"
        )

    if not post.body.strip():
        raise HTTPException(
            status_code=422,
            detail="Body cannot be empty"
        )
    created_at = datetime.now(timezone.utc)

    if post.expires_at.tzinfo is None:
        raise HTTPException(
            status_code=422,
            detail="Expiry time must include a timezone"
        )

    expires_at = post.expires_at.astimezone(timezone.utc)

    if expires_at <= created_at:
        raise HTTPException(
            status_code=422,
            detail="Expiry time must be in the future"
        )

    if len(post.topics) != len(set(post.topics)):
        raise HTTPException(status_code=422, detail="Duplicate topics are not allowed")
    
    topics = []

    for topic_name in post.topics:
        topic = (
            db.query(models.Topic)
            .filter(models.Topic.name == topic_name)
            .first()
        )
        if topic is None:
            raise HTTPException(status_code=422, detail="Invalid topic")
        topics.append(schemas.TopicPublic(id=topic.id, name=topic.name))

    db_post = models.Post(
        author_id=current_user.id,
        title=post.title.strip(),
        body=post.body.strip(),
        created_at=created_at,
        expires_at=expires_at
    )

    db.add(db_post)
    db.commit()
    db.refresh(db_post)

    for topic in topics:
        db.execute(
            models.posts_topics.insert().values(
                post_id=db_post.id,
                topic_id=topic.id
            )
        )
    db.commit()

    return _post_public(db, db_post, topics)

@router.get("/", response_model=list[schemas.PostPublic])
def get_posts(
    topic: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    valid_topics = ["Politics", "Health", "Sport", "Tech"]
    valid_statuses = ["Live", "Expired"]

    if topic is not None and topic not in valid_topics:
        raise HTTPException(status_code=422, detail="Invalid topic")

    if status is not None and status not in valid_statuses:
        raise HTTPException(status_code=422, detail="Invalid status")

    query = db.query(models.Post)

    if topic is not None:
        query = (
            query
            .join(models.posts_topics, models.Post.id == models.posts_topics.c.post_id)
            .join(models.Topic, models.Topic.id == models.posts_topics.c.topic_id)
            .filter(models.Topic.name == topic)
        )

    posts = query.all()
    if status is not None:
        filtered_posts = []

        for post in posts:
            if status == "Live" and not is_post_expired(post):
                filtered_posts.append(post)

            elif status == "Expired" and is_post_expired(post):
                filtered_posts.append(post)

        posts = filtered_posts

    return _posts_public(db, posts)

@router.get("/{post_id}", response_model=schemas.PostPublic)
def get_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    post = db.query(models.Post).filter(models.Post.id == post_id).first()
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")
    return _posts_public(db, [post])[0]


@router.put("/{post_id}/reaction", response_model=schemas.ReactionResponse)
def react_to_post(
    post_id: int,
    reaction_data: schemas.ReactionCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    post = db.query(models.Post).filter(
        models.Post.id == post_id
    ).first()

    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")

    if is_post_expired(post):
        raise HTTPException(status_code=409, detail="Post has expired")

    if post.author_id == current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot react to your own post"
        )

    counts = apply_reaction(
        db=db,
        post_id=post_id,
        user_id=current_user.id,
        reaction=reaction_data.value
    )

    db.commit()

    return counts


@router.post(
    "/{post_id}/comments",
    response_model=schemas.CommentPublic,
    status_code=201
)
def create_comment(
    post_id: int,
    comment_data: schemas.CommentCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    post = db.query(models.Post).filter(
        models.Post.id == post_id
    ).first()

    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")

    if is_post_expired(post):
        raise HTTPException(status_code=409, detail="Post has expired")

    if not comment_data.body.strip():
        raise HTTPException(
            status_code=422,
            detail="Comment cannot be empty"
        )

    comment = models.Comment(
        post_id=post_id,
        user_id=current_user.id,
        body=comment_data.body.strip(),
        created_at=datetime.now(timezone.utc)
    )

    db.add(comment)
    db.commit()
    db.refresh(comment)

    return _comment_public(comment)