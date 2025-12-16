import asyncio
from datetime import datetime
import tempfile
import ffmpeg
import os
from concurrent.futures import ProcessPoolExecutor

from aiogram import types, F

from sqlalchemy.ext.asyncio import AsyncSession

from database.models import User
from sqlalchemy import select

from .router import convert_router
from config import config

conversion_semaphore = asyncio.Semaphore(int(config['rate_limit']['MAX_CONVERT']))
executor = ProcessPoolExecutor(max_workers=int(config['rate_limit']['MAX_CONVERT']))

def run_ffmpeg_convert(src_path: str, out_path: str) -> tuple[bool, str]:
    try:
        probe = ffmpeg.probe(src_path)
        has_audio = any(stream['codec_type'] == 'audio' for stream in probe['streams'])

        input_stream = ffmpeg.input(src_path)
        vid = input_stream.video.filter('crop', 'min(in_w,in_h)', 'min(in_w,in_h)').filter('scale', 480, 480)

        if has_audio:
            aud = input_stream.audio
            output = ffmpeg.output(vid, aud, out_path, vcodec='libx264', acodec='aac', t=60, preset='fast', crf=28)
        else:
            output = ffmpeg.output(vid, out_path, vcodec='libx264', t=60, preset='fast', crf=28)

        output.overwrite_output().run()
        return True, "ok"
    except Exception as e:
        return False, str(e)



@convert_router.message(F.video)
async def handle_convert(msg: types.Message, database: AsyncSession):
    if msg.video.duration >= 60 or msg.video.file_size >= int(config['rate_limit']['MAX_FILE_SIZE']):
        await msg.answer("""<b>من نمیتونم این ویدیو رو برات به گردالی(ویدیو مسیج) تبدیل کنم.💔💔
</b>
ویدیویی که میفرستی باید
📍 کمتر از یک دقیقه باشه
📍 حجمش کمتر از 10 مگابایت باشه""")
        return

    await msg.answer("<b>🌃 یوخده صبر کن دارم آماده ش میکنیم...</b>")
    async with database() as session:
        result = await session.execute(
            select(User)
            .where(User.user_id == str(msg.from_user.id))
        )
        user = result.scalar_one_or_none()

        user.last_convert = datetime.now()
        session.add(user)
        await session.commit()

    file = await msg.bot.get_file(msg.video.file_id)
    original = await msg.bot.download_file(file.file_path)

    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as src, \
         tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as out:
        src.write(original.read())
        src_path = src.name
        out_path = out.name

    try:
        async with conversion_semaphore:
            loop = asyncio.get_event_loop()
            success, result = await loop.run_in_executor(executor, run_ffmpeg_convert, src_path, out_path)

            if not success:
                await msg.answer("<b>❌ تبدیل ویدیو به مشکل خورد. لطفا یه ویدیوی دیگه امتحان کن!</b>\n\n📎 خطا: <code>{}</code>".format(result))
                return

        with open(out_path, "rb") as final_video:
            await msg.bot.send_video_note(
                chat_id=msg.chat.id,
                video_note=types.input_file.BufferedInputFile(
                    file=final_video.read(),
                    filename="video_note.mp4"
                )
            )
            bot = await msg.bot.get_me()
            await msg.answer("""<b>بوووووم 🧨🧨

اگه با ربات حال کردیو این داستانا رباتو به یه چار تا ا رفیقات معرفی کن🩵
@{}
</b>
قوربون اون مرامت....""".format(bot.username))
    finally:
        os.remove(src_path)
        os.remove(out_path)
