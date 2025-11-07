from typing import Optional, List

from sqlalchemy import DateTime, Integer, String, Text, ForeignKey, Boolean
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from datetime import datetime

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)  # Хеш пароля
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )

    # Связь с шоу: один пользователь → много шоу
    shows: Mapped[List["Show"]] = relationship(
        "Show", back_populates="user", cascade="all, delete-orphan"
    )

class Show(Base):
    __tablename__ = "shows"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    type: Mapped[Optional[str]] = mapped_column(String(50))
    stat: Mapped[Optional[str]] = mapped_column(String(50), default='Смотрю')
    notes: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )

    # Привязка к пользователю
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False
    )
    user: Mapped["User"] = relationship("User", back_populates="shows")


    # Связь с эпизодами
    episodes: Mapped[List["Episode"]] = relationship(
        "Episode", back_populates="show", cascade="all, delete-orphan"
    )


class Episode(Base):
    __tablename__ = "episodes"


    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    show_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("shows.id"), nullable=False
    )
    season: Mapped[int] = mapped_column(Integer, nullable=False)
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[Optional[str]] = mapped_column(String(255))
    release_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    watched: Mapped[bool] = mapped_column(Boolean, default=False)
    source_html: Mapped[Optional[str]] = mapped_column(Text)

    # Обратная связь к шоу
    show: Mapped["Show"] = relationship("Show", back_populates="episodes")
