from pydantic import BaseModel, ConfigDict, EmailStr, Field
from datetime import datetime
from typing import Literal

class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=6)

class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)

class UserResponse(BaseModel):
    id: int
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr

    model_config = ConfigDict(from_attributes=True)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str

class PostCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1)
    expires_at: datetime
    topic_ids: list[int] = Field(min_length=1)

class ReactionCreate(BaseModel):
    reaction: Literal["like", "dislike"]

class ReactionResponse(BaseModel):
    likes: int
    dislikes: int

class CommentCreate(BaseModel):
    body: str = Field(min_length=1)

class TopicPublic(BaseModel):
    id: int
    name: str = Field(min_length=1, max_length=100)

class CommentAuthorPublic(BaseModel):
    id: int
    username: str
    model_config = ConfigDict(from_attributes=True)

class CommentPublic(BaseModel):
    id: int
    post_id: int
    author: CommentAuthorPublic = Field(validation_alias="user")
    body: str = Field(min_length=1)
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ReactionCounts(BaseModel):
    likes: int
    dislikes: int

class PostPublic(BaseModel):
    id: int
    author_id: int
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1)
    created_at: datetime
    expires_at: datetime
    topics: list[TopicPublic]
    reactions: ReactionCounts
    comments: list[CommentPublic]

    model_config = ConfigDict(from_attributes=True)