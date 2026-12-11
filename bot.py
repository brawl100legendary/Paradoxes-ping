import asyncio
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

# Можно задать через переменные окружения или вписать напрямую
BOT_TOKEN = os.getenv("BOT_TOKEN", "9004934182:AAG3hzDACg2-U5VgG7KUnT5ozzcTkaoG_6s")
CHAT_ID = int(os.getenv("CHAT_ID", "-1003516894963"))
THREAD_ID = int(os.getenv("THREAD_ID", "5"))
TZ = ZoneInfo("Asia/Almaty")

# Бесконечные циклы запускаются в 19:55 по Asia/Almaty от опорных дат
ANCHOR_5D = datetime(2026, 12, 11, 19, 55, tzinfo=TZ)
ANCHOR_10D = datetime(2026, 12, 16, 19, 55, tzinfo=TZ)


async def send_and_pin(bot: Bot, text: str) -> None:
    msg = await bot.send_message(
        chat_id=CHAT_ID,
        message_thread_id=THREAD_ID,
        text=text,
    )
    try:
        await bot.pin_chat_message(
            chat_id=CHAT_ID,
            message_id=msg.message_id,
            disable_notification=False,
        )
    except TelegramBadRequest as err:
        print(f"[WARN] Не удалось закрепить сообщение: {err}")


async def hell_season_job(bot: Bot) -> None:
    text = (
        "🔥 <b>Начинается новый сезон ада!</b>\n"
        "Время: 19:55 (Asia/Almaty)\n"
        "@all всем общий сбор!"
    )
    await send_and_pin(bot, text)


async def season_5d_job(bot: Bot) -> None:
    text = (
        "⚔️ <b>Новый Сезон!</b>\n"
        "Цикл каждые 5 дней • 19:55 (Asia/Almaty)\n"
        "@all заходим и проверяем прогресс!"
    )
    await send_and_pin(bot, text)


async def colonies_10d_job(bot: Bot) -> None:
    text = (
        "🏰 <b>Новый Сезон, Новые Сезонные Колонии!</b>\n"
        "Цикл каждые 10 дней • 19:55 (Asia/Almaty)\n"
        "@all всем внимание!"
    )
    await send_and_pin(bot, text)


async def main() -> None:
    if BOT_TOKEN == "ВСТАВЬТЕ_ТОКЕН_БОТА" or not BOT_TOKEN:
        raise ValueError("Укажите BOT_TOKEN перед запуском бота.")

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    scheduler = AsyncIOScheduler(timezone=TZ)

    # 1. Каждое воскресенье в 19:55 — бесконечно
    scheduler.add_job(
        hell_season_job,
        trigger=CronTrigger(day_of_week="sun", hour=19, minute=55, timezone=TZ),
        args=[bot],
        id="hell_season_weekly",
        replace_existing=True,
    )

    # 2. Каждые 5 дней в 19:55 — бесконечно начиная с 11.12.2026
    scheduler.add_job(
        season_5d_job,
        trigger=IntervalTrigger(days=5, start_date=ANCHOR_5D, timezone=TZ),
        args=[bot],
        id="season_5d_infinite",
        replace_existing=True,
    )

    # 3. Каждые 10 дней в 19:55 — бесконечно начиная с 16.12.2026
    scheduler.add_job(
        colonies_10d_job,
        trigger=IntervalTrigger(days=10, start_date=ANCHOR_10D, timezone=TZ),
        args=[bot],
        id="colonies_10d_infinite",
        replace_existing=True,
    )

    scheduler.start()
    print("Бот запущен. Бесконечные задачи активны (19:55, Asia/Almaty).")

    try:
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown(wait=False)
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
  
