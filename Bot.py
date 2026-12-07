import os
import asyncio
import time
from collections import defaultdict
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.types import Message

# Токен бота берется из настроек Render (Environment Variables)
BOT_TOKEN = os.environ.get("BOT_TOKEN")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Настройки таймеров
COOLDOWN_SECONDS = 3600  # 1 час (3600 сек) между автоответами одному человеку
SPAM_WINDOW = 10         # Окно в 10 секунд для проверки на флуд
SPAM_LIMIT = 4           # Сколько сообщений за 10 секунд считать флудом

# Тексты для владельца магазина
WELCOME_TEXT = """Привет ♡ Я владелец магазина звёзд.

Если хочешь купить звёзды — пиши моему менеджеру @юзернейм_менеджера, он оформит всё максимально быстро ⭐️

Если у тебя вопрос по сотрудничеству, рекламе или опту — напиши всю суть одним сообщением, и я отвечу, как освобожусь ✨"""

SPAM_TEXT = """Пожалуйста, без флуда ❣️

Когда прилетает много сообщений подряд, диалог улетает вниз, и я увижу его в последнюю очередь. За продолжение придётся закрыть доступ к чату — сформулируй всё одним текстом и ожидай ♡"""

# Память таймеров
last_reply_time = {}
spam_warned_time = {}
user_msg_timestamps = defaultdict(list)

# Ловим входящие сообщения в бизнес-чатах
@dp.business_message()
async def handle_business_message(message: Message):
    # Игнорируем твои собственные исходящие сообщения
    if not message.from_user or message.from_user.id != message.chat.id:
        return

    user_id = message.from_user.id
    now = time.time()

    # 1. Считаем сообщения за последние 10 секунд
    user_msg_timestamps[user_id].append(now)
    user_msg_timestamps[user_id] = [
        t for t in user_msg_timestamps[user_id] if now - t <= SPAM_WINDOW
    ]

    # 2. Проверка на флуд (4+ сообщений за 10 секунд)
    if len(user_msg_timestamps[user_id]) >= SPAM_LIMIT:
        if now - spam_warned_time.get(user_id, 0) >= COOLDOWN_SECONDS:
            spam_warned_time[user_id] = now
            last_reply_time[user_id] = now
            await message.answer(SPAM_TEXT)
        return

    # 3. Обычный автоответ (раз в час)
    if now - last_reply_time.get(user_id, 0) >= COOLDOWN_SECONDS:
        last_reply_time[user_id] = now
        await message.answer(WELCOME_TEXT)

# Мини-сервер для Render, чтобы бот не засыпал
async def health_check(request):
    return web.Response(text="Owner Business Bot is alive!")

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

async def main():
    await start_web_server()
    print("Бизнес-бот владельца успешно запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
