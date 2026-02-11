import asyncio
import logging

from zoneinfo import ZoneInfo

from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode

from sqlalchemy.ext.asyncio import async_sessionmaker
from database import run, utils

from config import config

from middlewares.database import DatabaseMiddleware
from middlewares.admin import AdminMiddleware
from middlewares.join_required import JoinRequiredMiddleware
from middlewares.rate_limit import RateLimitMiddleware

from handlers.start import start_router
from handlers.admin import admin_router
from handlers.convert import convert_router

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from tasks.backup_db import backup_database

def initialize_logging():
    logging.basicConfig(level=logging.INFO)


async def main():
    # logging
    initialize_logging()

    # use proxy
    session = None
    if config['proxy']['address']:
        session = AiohttpSession(proxy=config['proxy']['ADDRESS'])
    
    # initialize bot
    bot = Bot(token=config["bot"]["TOKEN"],
              session=session,
              default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()


    # database
    db_engin = await run.init_db(database_url=config['database']['ADDRESS'])
    async_session = async_sessionmaker(db_engin, expire_on_commit=False)
    
    await utils.initialize_db(async_session, bot.id, config['bot']['OWNER_ID'])
    
    
    # routers
    dp.include_routers(start_router)
    dp.include_routers(admin_router)
    dp.include_routers(convert_router)
    
    # middlewares 
    dp.update.middleware(DatabaseMiddleware(async_session))

    admin_router.message.middleware(AdminMiddleware())
    admin_router.callback_query.middleware(AdminMiddleware())

    convert_router.message.middleware(JoinRequiredMiddleware())
    convert_router.callback_query.middleware(JoinRequiredMiddleware())   

    convert_router.message.middleware(RateLimitMiddleware(limit=int(config['rate_limit']['TIME_LIMIT'])))
    convert_router.callback_query.middleware(RateLimitMiddleware(limit=int(config['rate_limit']['TIME_LIMIT'])))  
    # tasks
    scheduler = AsyncIOScheduler()

    trigger = CronTrigger(
        hour=config['db_backup']['CRON'].split()[0],
        minute=config['db_backup']['CRON'].split()[1],
        timezone=ZoneInfo(config['db_backup']['TIMEZONE'])
    )
    scheduler.add_job(
        backup_database,
        trigger=trigger,
        kwargs={
            "bot": bot,
            "owner_id": config['bot']['OWNER_ID'],
            "database_url": config['database']['ADDRESS']
        },
    )
    # start polling
    #‌TODO:‌proxy usage
    try:
        scheduler.start()
        await dp.start_polling(bot)
    except KeyboardInterrupt:
        logging.info("[!] Pooling stopped.")


if __name__ == "__main__":
    asyncio.run(main())
