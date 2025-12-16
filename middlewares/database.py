from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database.models import BotInfo, User

class DatabaseMiddleware(BaseMiddleware):
    def __init__(self, async_session: AsyncSession) -> None:
        self.async_session = async_session
        super().__init__()
    
    async def __call__(self, 
                        handler: Callable[[TelegramObject, 
                        Dict[str, Any]], Awaitable[Any]], 
                        event: TelegramObject, 
                        data: Dict[str, Any]) -> Any:
        #‌ only work in private chats
        if data['event_chat'].type != 'private':
            return
        
        data['database'] = self.async_session
        
        # add user to users
        async with self.async_session() as session:
            result = await session.execute(
                select(User).where(User.user_id == str(event.event.from_user.id))
            )

            if not result.scalar_one_or_none():
                result = await session.execute(
                select(BotInfo).where(BotInfo.bot_id == str(event.bot.id)))
                user = User(user_id=str(event.event.from_user.id))
                user.bots.append(result.scalar_one_or_none())
                session.add(user)

            await session.commit()


        return await handler(event, data)
