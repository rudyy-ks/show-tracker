from pydantic import BaseModel
from typing import Optional

class UserBase(BaseModel):
    username: str
    email: str

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: int

    class Config:
        orm_mode = True

class ShowBase(BaseModel):
    title: str
    url: str
    type: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None

class ShowCreate(ShowBase):
    pass

class Show(ShowBase):
    id: int
    user_id: int
    created_at: str

    class Config:
        orm_mode = True

class EpisodeBase(BaseModel):
    season: int
    number: int
    title: Optional[str] = None
    release_date: Optional[str] = None
    watched: bool = False

class EpisodeCreate(EpisodeBase):
    show_id: int

class Episode(EpisodeBase):
    id: int
    show_id: int

    class Config:
        orm_mode = True
