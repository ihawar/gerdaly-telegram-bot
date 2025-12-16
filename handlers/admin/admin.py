import asyncio

from aiogram import types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database.models import BotInfo, User, bot_user_table, Admin, Channel

from keyboards import InlineConstructor
from states.admin import GlobalMessage, AddAdmin, AddChannel

from .router import admin_router


@admin_router.message(Command("admin"))
async def admin(message: types.Message, bot_info: BotInfo, is_owner: bool, state: FSMContext, database: AsyncSession):
    await state.clear()
    async with database() as session:
        result = await session.execute(
        select(func.count(User.id))
        .join(bot_user_table, User.id == bot_user_table.c.user_id)
        .join(BotInfo, BotInfo.id == bot_user_table.c.bot_id)
        .where(BotInfo.bot_id == str(message.bot.id))
    )
    count =  result.scalar_one()

    txt = f"""سلام عشق داداش👋
👯 تعداد کاربرای ربات: {count} 

شنیدم اومدی منو مدیریت کنی، از این دکمه ها استفاده کن.
"""

    await message.answer(txt, 
                         reply_markup=InlineConstructor._create_kb(*markup_generator(is_owner, bot_info.is_on)))


@admin_router.callback_query(F.data == "toggle_bot")
async def toggle_bot(cb: types.CallbackQuery, bot_info: BotInfo, is_owner: bool, database: AsyncSession):
    if not is_owner:
        await cb.message.delete()
        return
    bot_info.is_on = not bot_info.is_on
    async with database() as session:
        session.add(bot_info)
        await session.commit()

    await cb.answer("وضعیت ربات آپدیت شد✅")
    await cb.message.edit_reply_markup(
        reply_markup=InlineConstructor._create_kb(*markup_generator(is_owner, bot_info.is_on))
        )

 
def markup_generator(is_owner, is_on):
    if is_owner:
        kb = [
            {
            "text": "{} روشن/ خاموش ".format("🟢" if is_on else "🔴"),
            "callback_data": "toggle_bot"
            },
            {
                "text": "🛵 مدیریت ادمین ها",
                "callback_data": "manage_admins"
            },
            {
                "text": "✈️ مدیریت کانال ها",
                "callback_data": "manage_channels"
            },
                    {
                "text": "📝 ارسال پیام عمومی",
                "callback_data": "send_global"
            },
        ]
        schema = [1, 2, 1]
    else:
        kb = [
            {
                "text": "👨‍💻 مدیریت کانال ها",
                "callback_data": "manage_channels"
            },
                    {
                "text": "📝 ارسال پیام عمومی",
                "callback_data": "send_global"
            },
        ]
        schema = [1, 1]

    return kb, schema


# -- Send global message --
@admin_router.callback_query(F.data == "send_global")
async def start_send_global(cb: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(GlobalMessage.message)
    msg = """<b>📝 ارسال پیام عمومی
</b>

حالا فقط کافیه پیامی که میخوای رو ارسال کنی:
برای کنسل کردن دستور /admin رو بفرس.
"""
    await cb.message.edit_text(msg)



@admin_router.message(GlobalMessage.message)
async def send_global(msg: types.Message,  state: FSMContext, bot_info: BotInfo):
    await state.clear()

    await msg.answer("""درحال ارسال پیام ...

🚽 اینکار ممکنه یکم طول بکشه""")
    
    # send the msg copy to every user
    semaphore = asyncio.Semaphore(20)

    async def send_to_user(user):
        async with semaphore:
            try:
                await msg.send_copy(
                    chat_id=int(user.user_id),
                )
            except Exception:
                ...
            await asyncio.sleep(0.05)

    await asyncio.gather(*(send_to_user(user) for user in bot_info.users))

    await msg.answer("🚀 صدای شما به گوش همگان رسید.")


# -- Manage admins --
@admin_router.callback_query(F.data == "manage_admins")
async def manage_admins(cb: types.CallbackQuery,  is_owner: bool, bot_info: BotInfo):
    if not is_owner:
        return
    
    txt = """<b>🛵 مدیریت ادمین ها
اینجا میتونی ادمین هاتو مدیریت کنی!
</b>
🩸 اگه ادمینی بی تربیتی کرد روش کلیک کن تا حذف بشه

➕ اگه میخوای ادمین جدیدم بیاری روی افزودن ادمین بزن
"""
    admins: list[Admin] = bot_info.admins
    owner_id: Admin = bot_info.owner.user_id
    
    kb = [{"text": f"🩸 {admin.user_id}", "callback_data": f"delete_admin_{admin.user_id}"} for admin in admins if admin.user_id != owner_id]
    kb.append(        {
            "text": "➕ افزودن ادمین",
            "callback_data": "add_admin" 
        })
    
    schema = [2 for _ in range((len(admins) - 1) // 2)]
    if (len(admins) - 1) % 2:
        schema.append(1)
    schema.append(1)

    await cb.message.edit_text(txt, 
                         reply_markup=InlineConstructor._create_kb(kb, schema))


@admin_router.callback_query(F.data == "add_admin")
async def start_add_admin(cb: types.CallbackQuery, state: FSMContext, is_owner: bool):
    if not is_owner:
        return
    
    await state.clear()
    await state.set_state(AddAdmin.admin_id)
    txt = """<b>🐻 آیدی عددی ادمین جدیدتو واسم بفرست
</b>
اگه پشیمون شدی از دستور /admin استفاده کن.
"""
    await cb.message.edit_text(txt)


@admin_router.message(AddAdmin.admin_id)
async def add_admin(msg: types.Message, database: AsyncSession, is_owner: bool, bot_info: BotInfo, state: FSMContext):
    if not is_owner:
        return
    try:
        user = await msg.bot.get_chat(msg.text)
    except Exception:
        await msg.answer("نه نه نه! یا آیدی عددی درست نیست یا طرف هنوز باتو استارت نکرده.")
        await state.clear()
        return 
    try:
        async with database() as session:
            result = await session.execute(
                select(Admin).where(Admin.user_id == str(user.id))
            )
            new_admin = result.scalar_one_or_none()
            if not new_admin:
                new_admin = Admin(user_id=str(user.id))
                session.add(new_admin)
                await session.flush() 

            bot_info.admins.append(new_admin)
            session.add(bot_info)
            await session.commit()

    except Exception:
        await msg.answer("یه مشکلی موقع اضافه کردن ادمین جدید پیش اومد. چک کن ببین قبلا اضافه ش نکردی؟")
        await state.clear()
        return  
    
    await state.clear()
    await msg.answer("🦊 ادمین با موفقیت اضافه شد.")


@admin_router.callback_query(F.data.startswith("delete_admin_"))
async def delete_admin(cb: types.CallbackQuery, is_owner: bool, database: AsyncSession, bot_info: BotInfo):
    if not is_owner:
        return
    admin_id = cb.data.split("_")[-1]
    async with database() as session:
        for admin in bot_info.admins:
            if admin.user_id == admin_id:
                bot_info.admins.remove(admin)
                break

        session.add(bot_info)
        await session.commit()
    
    await manage_admins(cb,  is_owner, bot_info)


# # -- Manage channels --
@admin_router.callback_query(F.data == "manage_channels")
async def manage_channels(cb: types.CallbackQuery, bot_info: BotInfo):
    txt = """<b>✈️ مدیریت کانال ها

کانالای اینجا برای جوین اجباری استفاده میشن.
</b>
🩸 با کلیک روی کانال اون رو از لیست میتونی حذف کنی.

➕ با اینم میتونی یه کانال یا گپ اضافه کنی
"""
    kb = []
    for channel in bot_info.channels:
        kb.append(
            {"text": channel.chat_name, "callback_data": f"delete_channel_{channel.chat_id}"})


    kb.append(        {
            "text": "➕ افزودن کانال",
            "callback_data": "add_channel" 
        })
    
    schema = [2 for _ in range((len(bot_info.channels)) // 2)]
    if (len(bot_info.channels)) % 2:
        schema.append(1)
    schema.append(1)

    await cb.message.edit_text(txt, 
                         reply_markup=InlineConstructor._create_kb(kb, schema))


@admin_router.callback_query(F.data == "add_channel")
async def start_add_channel(cb: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(AddChannel.channel_id)
    txt = """<b>🦏 آیدی، یوزرنیم یا لینک کانال رو واسم بفرست
</b>
اگه پشیمون شدی از دستور /admin استفاده کن.
"""
    await cb.message.edit_text(txt)


@admin_router.message(AddChannel.channel_id)
async def add_channel(msg: types.Message, database: AsyncSession, bot_info: BotInfo, state: FSMContext):
    try:
        chat = await msg.bot.get_chat(msg.text)
    except Exception as e:
        await msg.answer("نه نه داداش! با این نشد چت رو شناسایی کنم.")
        return 
    try:
        async with database() as session:
            result = await session.execute(
                select(Channel).where(Channel.chat_id == str(chat.id))
            )
            new_channel = result.scalar_one_or_none()
            if not new_channel:
                link = chat.invite_link or f't.me/{chat.username}'
                new_channel = Channel(chat_id=str(chat.id),
                                      chat_name=chat.full_name,
                                      chat_link=link)
                session.add(new_channel)
                await session.flush() 

            bot_info.channels.append(new_channel)
            session.add(bot_info)
            await session.commit()

    except Exception:
        await msg.answer("یه مشکلی پیش اومد. شاید از قبل این کانال رو اضافه کرده بودی.")
        await state.clear()
        return  
    
    await state.clear()
    await msg.answer("🐨 کانال با موفقیت اضافه شد.")


@admin_router.callback_query(F.data.startswith("delete_channel_"))
async def delete_channel(cb: types.CallbackQuery, database: AsyncSession, bot_info: BotInfo):
    channel_id = cb.data.split("_")[-1]
    async with database() as session:
        for channel in bot_info.channels:
            if channel.chat_id == channel_id:
                bot_info.channels.remove(channel)
                break

        session.add(bot_info)
        await session.commit()
    
    await manage_channels(cb, bot_info)
