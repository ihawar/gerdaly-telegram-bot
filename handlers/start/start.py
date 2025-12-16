from aiogram import types
from aiogram.utils import formatting
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext

from .router import start_router



@start_router.message(CommandStart())
async def start_handler(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("""<b>سلام  {name} 👋 روبراهی سلطان دیگه؟ 
به ربات تبدیل ویدیو به ویدیو مسیج خوش اومدی🩵
</b>
ویدیویی که داریو ارسال کن تا گردالیش(ویدیو مسیج) کنم واست.
""".format(name=formatting.TextMention(message.from_user.first_name, user=message.from_user).as_html()))
