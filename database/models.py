from typing import List, Optional
from sqlalchemy.orm import DeclarativeBase, relationship, Mapped, mapped_column
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy import  Table, ForeignKey, Boolean, Column, DateTime
from datetime import datetime

class Base(AsyncAttrs, DeclarativeBase):
    pass

bot_admin_table = Table(
    "bot_admin", Base.metadata,
    Column("bot_id", ForeignKey("bots.id"), primary_key=True),
    Column("admin_id", ForeignKey("admins.id"), primary_key=True)
)

bot_channel_table = Table(
    "bot_channel", Base.metadata,
    Column("bot_id", ForeignKey("bots.id"), primary_key=True),
    Column("channel_id", ForeignKey("channels.id"), primary_key=True)
)

bot_user_table = Table(
    "bot_user", Base.metadata,
    Column("bot_id", ForeignKey("bots.id"), primary_key=True),
    Column("user_id", ForeignKey("users.id"), primary_key=True)
)

class BotInfo(Base):
    __tablename__ = "bots"

    id: Mapped[int] = mapped_column(primary_key=True)
    bot_id: Mapped[str] = mapped_column(unique=True)
    is_on: Mapped[bool] = mapped_column(Boolean, default=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("admins.id"))
    owner: Mapped["Admin"] = relationship()

    admins: Mapped[List["Admin"]] = relationship(
        secondary=bot_admin_table,
        back_populates="bots"
    )

    channels: Mapped[Optional[List["Channel"]]] = relationship(
        secondary=bot_channel_table,
        back_populates="bots"
    )

    users: Mapped[Optional[List["User"]]] = relationship(
        secondary=bot_user_table,
        back_populates="bots"
    )

class Admin(Base):
    __tablename__ = "admins"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(unique=True)

    bots: Mapped[List["BotInfo"]] = relationship(
        secondary=bot_admin_table,
        back_populates="admins"
    )

class Channel(Base):
    __tablename__ = "channels"

    id: Mapped[int] = mapped_column(primary_key=True)
    chat_id: Mapped[str] = mapped_column(unique=True)
    chat_name: Mapped[str]
    chat_link: Mapped[str]

    bots: Mapped[List["BotInfo"]] = relationship(
        secondary=bot_channel_table,
        back_populates="channels"
    )

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(unique=True)
    last_convert: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    bots: Mapped[List["BotInfo"]] = relationship(
        secondary=bot_user_table,
        back_populates="users"
    )
