from .models import Admin, BotInfo
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession


async def initialize_db(async_session: AsyncSession, bot_id, owner_user_id):
    async with async_session() as session:
        # check for the admin
        result = await session.execute(
            select(Admin).where(Admin.user_id == owner_user_id)
        )
        owner_admin = result.scalar_one_or_none()

        if not owner_admin:
            owner_admin = Admin(user_id=owner_user_id)
            session.add(owner_admin)
            await session.flush() 

        # check for the bot
        result = await session.execute(
            select(BotInfo).where(BotInfo.bot_id == bot_id)
            .options(selectinload(BotInfo.admins))
        )
        bot_info = result.scalar_one_or_none()


        if not bot_info:
            bot_info = BotInfo(bot_id=bot_id, owner=owner_admin)
            session.add(bot_info)
            bot_info.admins.append(owner_admin)
            await session.flush()
        else:
            bot_info.owner = owner_admin

            if owner_admin not in bot_info.admins:
                bot_info.admins.append(owner_admin)

        await session.commit()
