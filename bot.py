import asyncio
import os
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = -1003516894963
THREAD_ID = 5
TZ = ZoneInfo("Asia/Almaty")

ANCHOR_5D = date(2026, 12, 11)
ANCHOR_10D = date(2026, 12, 16)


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
    await send_and_pin(
        bot,
        "🔥 <b>Начинается новый сезон ада!</b>",
    )


async def season_5d_job(bot: Bot) -> None:
    await send_and_pin(
        bot,
        "⚔️ <b>Новый Сезон!</b>\n"
        "Заходите, бейте волны!",
    )


async def colonies_10d_job(bot: Bot) -> None:
    await send_and_pin(
        bot,
        "🏰 <b>Новый Сезон, Новые Сезонные Колонии!</b>",
    )


async def wait_until_exact_time(target_hour: int, target_minute: int) -> None:
    now = datetime.now(TZ)
    target = datetime.combine(now.date(), time(target_hour, target_minute, 0), tzinfo=TZ)
    delay = (target - now).total_seconds()
    # Ждём до 19:55:00 (до 60 минут запаса, чтобы при раннем запуске не ушло раньше, а при ручном тесте днём не висло)
    if 0 < delay <= 3600:
        print(f"Ожидание точного времени 19:55 ({delay:.1f} сек)...")
        await asyncio.sleep(delay)
    now = datetime.now(TZ)
    target = datetime.combine(now.date(), time(target_hour, target_minute, 0), tzinfo=TZ)
    delay = (target - now).total_seconds()
    # Ждём, если скрипт запустился раньше 19:55 (но не более 40 минут, чтобы не зависнуть при ручном тесте днём)
    if 0 < delay <= 2400:
        print(f"Ожидание точного времени 19:55 ({delay:.1f} сек)...")
        await asyncio.sleep(delay)


async def run_once_for_today(bot: Bot) -> None:
    today = datetime.now(TZ).date()
    jobs_to_run = []

    if today.weekday() == 6:
        jobs_to_run.append(hell_season_job)

    diff_5d = (today - ANCHOR_5D).days
    if diff_5d >= 0 and diff_5d % 5 == 0:
        jobs_to_run.append(season_5d_job)

    diff_10d = (today - ANCHOR_10D).days
    if diff_10d >= 0 and diff_10d % 10 == 0:
        jobs_to_run.append(colonies_10d_job)

    if not jobs_to_run:
        print(f"[{today}] Сегодня нет запланированных уведомлений.")
        return

    await wait_until_exact_time(19, 55)

    for job in jobs_to_run:
        await job(bot)


async def main() -> None:
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    run_mode = os.getenv("RUN_MODE", "polling").lower()

    try:
        if run_mode == "once":
            await run_once_for_today(bot)
            return

        dp = Dispatcher()
        scheduler = AsyncIOScheduler(timezone=TZ)
        scheduler.add_job(
            hell_season_job,
            trigger=CronTrigger(day_of_week="sun", hour=19, minute=55, timezone=TZ),
            args=[bot],
            id="hell_season_weekly",
            replace_existing=True,
        )
        scheduler.add_job(
            season_5d_job,
            trigger=IntervalTrigger(
                days=5,
                start_date=datetime(2026, 12, 11, 19, 55, tzinfo=TZ),
                timezone=TZ,
            ),
            args=[bot],
            id="season_5d_infinite",
            replace_existing=True,
        )
        scheduler.add_job(
            colonies_10d_job,
            trigger=IntervalTrigger(
                days=10,
                start_date=datetime(2026, 12, 16, 19, 55, tzinfo=TZ),
                timezone=TZ,
            ),
            args=[bot],
            id="colonies_10d_infinite",
            replace_existing=True,
        )
        scheduler.start()
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
