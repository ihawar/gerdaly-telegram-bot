from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware, types
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import TelegramObject
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from database.models import BotInfo
from keyboards import InlineConstructor



class JoinRequiredMiddleware(BaseMiddleware):
    async def __call__(self, 
                        handler: Callable[[TelegramObject, Dict[str, Any]], 
                        Awaitable[Any]], 
                        event: TelegramObject, 
                        data: Dict[str, Any]) -> Any:
        database = data['database']
        # Fetch BotInfo with admins and owner preloaded
        async with database() as session:
            result = await session.execute(
                select(BotInfo)
                .where(BotInfo.bot_id == str(event.bot.id))
                .options(
                    selectinload(BotInfo.channels),
                    selectinload(BotInfo.admins),
                    selectinload(BotInfo.owner)
                )
            )
            bot_info = result.scalar_one_or_none()
            # check bot is on
            if not bot_info.is_on: 
                return

        for admin in bot_info.admins:
            if admin.user_id == str(event.from_user.id):
                return await handler(event, data)
            
        not_joined_channels = []
        for channel in bot_info.channels:
            try:
                chat = await event.bot.get_chat_member(chat_id=channel.chat_id, user_id=event.from_user.id)
                if type(chat) is types.ChatMemberLeft:
                    not_joined_channels.append(channel)
            except TelegramBadRequest:
                # the channels has a problem
                await event.bot.send_message(chat_id=bot_info.owner.user_id,
                                             text=f"The bot is not admin in chat: {channel.chat_name} {channel.chat_id} {channel.chat_link}")
            except Exception :
                await event.bot.send_message(chat_id=bot_info.owner.user_id,
                                             text=f"There was a problem with: {channel.chat_name} {channel.chat_id} {channel.chat_link}")
    
        if not not_joined_channels:
            return await handler(event, data)

        msg = """<b>تاج سرم من شرمنده تم ولی برای استفاده از ربات جوین این چنتا چنل شو☹️🩵
</b>
"""
        kb = [{"text": channel.chat_name, "url": channel.chat_link} for channel in not_joined_channels]
        schema = [1 for _ in range(len(not_joined_channels))]
        await event.bot.send_message(
            chat_id=event.chat.id,
            text=msg,
        reply_markup=InlineConstructor._create_kb(kb, schema)
        ) 
