#1. Основные понятия
# Handler                — функция, которая обрабатывает входящее событие и выполняет задачу.
# Router                 — объединяет обработчики по функциональным направлениям.
# Filter                 — проверяет условия, которым должно соответствовать событие для передачи обработчику.

# 2. Типы обработчиков
# 1. message             — входящие сообщения.
# 2. callback_query      — нажатия inline-кнопок.
# 3. edited_message      — редактирование сообщений.
# 4. inline_query        — inline-запросы через @имя_бота.
# 5. chat_member         — изменение статуса участников группы.
# 6. my_chat_member      — изменение статуса самого бота.

# 3. Типы фильтров
# 1. Command Filter      — проверка команд (/start, /help).
# 2. Text Filter         — проверка текста сообщения.
# 3. Content Type Filter — проверка типа содержимого (текст, фото, видео).
# 4. State Filter        — проверка текущего состояния FSM.
# 5. Chat Type Filter    — определение типа чата (личный, группа, супергруппа).

# 4. Структура Router
# 1. Main Router         — объединяет все роутеры приложения.
# 2. Users Router        — регистрация и профиль пользователей.
# 3. Product Router      — каталог и поиск товаров.
# 4. Cart Router         — управление корзиной.
# 5. Orders Router       — оформление и управление заказами.
# 6. Admin Router        — административное управление магазином.

import asyncio
import os

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from dotenv import load_dotenv

def get_bot_token() -> str:
    load_dotenv()
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Не найден BOT_TOKEN. Проверяем файл .env")
    return token.strip()

dp = Dispatcher()
commands_router = Router(name="commands")
messages_router = Router(name="messages")

@commands_router.message(CommandStart())
async def start_handler(message: Message) -> None:
    await message.answer("Hi! Я бот для изучения Router and Filters.")

@commands_router.message(Command("help"))
async def help_handler(message: Message) -> None:
    await message.answer(
        "Команды:\n/start — старт\n/help — помощь\n/about — о боте"
    )

@commands_router.message(Command("about"))
async def about_handler(message: Message) -> None:
    await message.answer("Это бот на Aiogram 3.")

@messages_router.message(F.text == "Привет")
async def greeting_handler(message: Message) -> None:
    await message.answer("И тебе не хворать!")

@messages_router.message(F.text)
async def text_handler(message: Message) -> None:
    await message.answer(f"Друг, ты написал: {message.text}")

async def main() -> None:
    dp.include_router(commands_router)
    dp.include_router(messages_router)

    bot = Bot(token=get_bot_token())
    async with bot:
        await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())