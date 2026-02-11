import os
from datetime import datetime
from aiogram import Bot
from aiogram.types import FSInputFile


async def backup_database(bot: Bot, 
                          owner_id: str,
                          database_url: str) -> None:
    
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")

    if database_url.startswith("sqlite+aiosqlite:///"):
        db_path = database_url.replace("sqlite+aiosqlite:///", "")
        if not os.path.isfile(db_path):
            raise FileNotFoundError(f"SQLite file not found: {db_path}")
        
        db_file = FSInputFile(db_path, filename=f"backup_{timestamp}.db")
        db_type = "SQLite"
    else:
        raise NotImplementedError("Only SQLite databases are supported for backup at this time.")
    await bot.send_document(chat_id=owner_id,
                           document=db_file,
                           caption=f"Database backup ({db_type}) - {timestamp}")
