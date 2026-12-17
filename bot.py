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
TARGETS = [
    (-1003516894963, 5),
    (-1003153173092, 95250),
]
TZ = ZoneInfo("Asia/Almaty")

ANCHOR_5D = date(2026, 12, 11)
ANCHOR_10D = date(2026, 12, 16)

HELL_SEASON_TEXT = (
    "🔥 <b>Начинается новый сезон ада!</b>\n"
    "<b>Поскорей бейте и получайте красные кристалы</b>"
)

SEASON_5D_TEXT = (
    "⚔️ <b>Новый Сезон!</b>\n"
    "<b>Собирайте сундуки и начинайте бить волны</b>"
)

COLONIES_10D_TEXT = (
    "🏰 <b>Новый Сезон, Новые Сезонные Колонии!</b>\n"
    "<b>Поскорее начинайте бить колонки и бить волны</b>"
)


def is_hell_day(d: date) -> bool:
    return d.weekday() == 6


def is_5d_day(d: date) -> bool:
    diff = (d - ANCHOR_5D).days
    return diff >= 0 and diff % 5 == 0


def is_10d_day(d: date) -> bool:
    diff = (d - ANCHOR_10D).days
    return diff >= 0 and diff % 10 == 0


def build_season_message(d: date) -> str | None:
    has_5d = is_5d_day(d)
    has_10d = is_10d_day(d)

    if has_10d:
        # Каждые 10 дней объединяем в одно сообщение, не сбивая 5-дневный цикл
        return f"{SEASON_5D_TEXT}\n\n{COLONIES_10D_TEXT}"
    if has_5d:
        return SEASON_5D_TEXT
    return None


async def send_and_pin(bot: Bot, text: str) -> None:
    for chat_id, thread_id in TARGETS:
        try:
            msg = await bot.send_message(
                chat_id=chat_id,
                message_thread_id=thread_id,
                text=text,
            )
            try:
                await bot.pin_chat_message(
                    chat_id=chat_id,
                    message_id=msg.message_id,
                    disable_notification=False,
                )
            except TelegramBadRequest as err:
                print(f"[WARN] Не удалось закрепить в {chat_id}/{thread_id}: {err}")
        except Exception as err:
            print(f"[ERROR] Не удалось отправить в {chat_id}/{thread_id}: {err}")


async def hell_season_job(bot: Bot) -> None:
    await send_and_pin(bot, HELL_SEASON_TEXT)


async def scheduled_season_job(bot: Bot) -> None:
    today = datetime.now(TZ).date()
    text = build_season_message(today)
    if text:
        await send_and_pin(bot, text)


async def wait_until_exact_time(target_hour: int, target_minute: int) -> None:
    now = datetime.now(TZ)
    target = datetime.combine(now.date(), time(target_hour, target_minute, 0), tzinfo=TZ)
    delay = (target - now).total_seconds()
    # Ждём до 19:55:00 (до 60 минут запаса, чтобы при раннем запуске не ушло раньше, а при ручном тесте днём не висло)
    if 0 < delay <= 3600:
        print(f"Ожидание точного времени 19:55 ({delay:.1f} сек)...")
        await asyncio.sleep(delay)


async def run_once_for_today(bot: Bot) -> None:
    today = datetime.now(TZ).date()
    messages_to_send: list[str] = []

    if is_hell_day(today):
        messages_to_send.append(HELL_SEASON_TEXT)

    season_msg = build_season_message(today)
    if season_msg:
        messages_to_send.append(season_msg)

    if not messages_to_send:
        print(f"[{today}] Сегодня нет запланированных уведомлений.")
        return

    await wait_until_exact_time(19, 55)

    for text in messages_to_send:
        await send_and_pin(bot, text)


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
            scheduled_season_job,
            trigger=IntervalTrigger(
                days=5,
                start_date=datetime(2026, 12, 11, 19, 55, tzinfo=TZ),
                timezone=TZ,
            ),
            args=[bot],
            id="season_5d_and_10d_unified",
            replace_existing=True,
        )
        scheduler.start()
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
