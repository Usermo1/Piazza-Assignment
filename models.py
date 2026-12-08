from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Table, UniqueConstraint, CheckConstraint
from sqlalchemy.orm import relationship
from database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    
    username = Column(String, nullable=False)

    email = Column(String, unique=True, index=True, nullable=False)

    hashed_password = Column(String, nullable=False)

    reactions = relationship("Reaction", back_populates = "user")

    comments = relationship("Comment", back_populates = "user")

posts_topics = Table(
    "posts_topics",
    Base.metadata,
    Column("post_id", Integer, ForeignKey("posts.id"), primary_key=True),
    Column("topic_id", Integer, ForeignKey("topics.id"), primary_key=True)
)

class Post(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True, index=True)
    
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    title = Column(String, nullable=False)

    body = Column(String, nullable=False)

    created_at = Column(DateTime, nullable=False)

    expires_at = Column(DateTime, nullable=False)

    reactions = relationship("Reaction", back_populates="post")

    comments = relationship("Comment", back_populates="post")

class Topic(Base):
    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, index=True)
    
    name = Column(String, unique=True, nullable=False)

class Reaction(Base):
    __tablename__ = "reactions"

    id = Column(Integer, primary_key=True, index=True)
    
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    reaction = Column(String, nullable=False)

    __table_args__ = (
        UniqueConstraint("post_id", "user_id"),
        CheckConstraint(
            "reaction IN ('like', 'dislike')",
            name="check_valid_reaction"
        ),
    )

    post = relationship("Post", back_populates="reactions")

    user = relationship("User", back_populates="reactions")

class Comment(Base):
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, index=True)
    
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    body = Column(String, nullable=False)

    created_at = Column(DateTime, nullable=False)

    post = relationship("Post", back_populates = "comments")

    user = relationship("User", back_populates = "comments")