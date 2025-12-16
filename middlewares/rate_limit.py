from datetime import datetime
from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update

from database.models import User
from sqlalchemy import select

class RateLimitMiddleware(BaseMiddleware):
    def __init__(self, limit: int=60) -> None:
        self.limit = limit
        super().__init__()
    
    async def __call__(self, 
                       handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]], 
                       event: Update, 
                       data: Dict[str, Any]) -> Any:
        current_time = datetime.now()
        
        # get the user
        database = data['database']
        async with database() as session:
            result = await session.execute(
                select(User)
                .where(User.user_id == str(event.from_user.id))
            )
            user = result.scalar_one_or_none()


            if user.last_convert:
                seconds_passed = (current_time - user.last_convert).total_seconds()
                if seconds_passed < self.limit:
                    await event.bot.send_message(chat_id=event.chat.id,
                                                 text=f"<b>شرمنده باید {int(self.limit - seconds_passed)} ثانیه صبر کنی قبل اینکه دوباره کاری بکنی🫀</b>")
                    return
                else:
                    user.last_convert = None
            
            return await handler(event, data)



    