from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from database.models import BotInfo

class AdminMiddleware(BaseMiddleware):
    async def __call__(self, 
                        handler: Callable[[TelegramObject, 
                        Dict[str, Any]], Awaitable[Any]], 
                        event: TelegramObject, 
                        data: Dict[str, Any]) -> Any:
        database = data['database']
        # Fetch BotInfo with admins and owner preloaded
        async with database() as session:
            result = await session.execute(
                select(BotInfo)
                .where(BotInfo.bot_id == str(event.bot.id))
                .options(
                    selectinload(BotInfo.admins),
                    selectinload(BotInfo.owner),
                    selectinload(BotInfo.channels),
                    selectinload(BotInfo.users)
                )
            )
            bot_info = result.scalar_one_or_none()

        is_admin = any(admin.user_id == str(event.from_user.id) for admin in bot_info.admins)
        if not is_admin:
            return
        
        is_owner = bot_info.owner and bot_info.owner.user_id == str(event.from_user.id)

        data['bot_info'] = bot_info
        data['is_owner'] = is_owner

        return await handler(event, data)
