import asyncio
import json
import logging
import os
from http.server import BaseHTTPRequestHandler
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    Update,
)


dp = Dispatcher()
logger = logging.getLogger(__name__)


def contact_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(
                text="📱 Отправить мой контакт",
                request_contact=True,
            )],
            [KeyboardButton(text="Отмена")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


async def ask_for_contact(message: Message):
    await message.answer(
        "Чтобы оставить заявку, нажмите кнопку и отправьте свой контакт.",
        reply_markup=contact_keyboard(),
    )


@dp.message(CommandStart())
async def start(message: Message, command: CommandObject):
    if command.args == "apply":
        await ask_for_contact(message)
        return

    if command.args == "course":
        await message.answer(
            "Курс Python для начинающих 🐍\n\n"
            "• основы языка и практика;\n"
            "• задачи после каждой темы;\n"
            "• итоговый учебный проект;\n"
            "• онлайн-формат.\n\n"
            "Чтобы оставить заявку, напишите /apply."
        )
        return

    await message.answer(
        "Привет! Я бот курса Python.\n\n"
        "Узнать о программе: /course\n"
        "Оставить заявку: /apply"
    )


@dp.message(Command("course"))
async def course_info(message: Message):
    await message.answer(
        "Курс Python для начинающих 🐍\n\n"
        "Изучим основы языка, решим практические задачи "
        "и создадим учебный проект.\n\n"
        "Для записи напишите /apply."
    )


@dp.message(Command("apply"))
async def apply(message: Message):
    await ask_for_contact(message)


@dp.message(F.contact)
async def receive_contact(message: Message, bot: Bot):
    contact = message.contact

    if contact.user_id != message.from_user.id:
        await message.answer(
            "Пожалуйста, отправьте свой контакт кнопкой ниже.",
            reply_markup=contact_keyboard(),
        )
        return

    admin_chat_id = os.getenv("ADMIN_CHAT_ID")
    if admin_chat_id:
        try:
            await bot.send_message(
                int(admin_chat_id),
                "Новая заявка на курс Python\n"
                f"Имя: {message.from_user.full_name}\n"
                f"Telegram: @{message.from_user.username or 'не указан'}\n"
                f"Телефон: {contact.phone_number}",
            )
        except (ValueError, Exception):
            logger.exception("Не удалось отправить заявку администратору")
            await message.answer(
                "Контакт получил, но не смог передать заявку администратору. "
                "Попробуйте позже.",
                reply_markup=ReplyKeyboardRemove(),
            )
            return

    await message.answer(
        "Спасибо! Заявка отправлена. Мы свяжемся с вами.",
        reply_markup=ReplyKeyboardRemove(),
    )


@dp.message(Command("cancel"))
@dp.message(F.text == "Отмена")
async def cancel(message: Message):
    await message.answer(
        "Хорошо, запись отменена.",
        reply_markup=ReplyKeyboardRemove(),
    )


@dp.message()
async def other_message(message: Message):
    await message.answer(
        "Выберите действие: /course — узнать о курсе, /apply — записаться."
    )


async def process_update(token: str, update_data: dict):
    bot = Bot(token=token)
    try:
        update = Update.model_validate(update_data, context={"bot": bot})
        await dp.feed_update(bot, update)
    finally:
        await bot.session.close()


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return

        html_path = Path(__file__).resolve().parent.parent / "index.html"

        try:
            html = html_path.read_bytes()
        except OSError:
            self.send_error(500, "index.html not found")
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html)

    def do_POST(self):
        if self.path != "/api/webhook":
            self.send_error(404)
            return

        token = os.getenv("BOT_TOKEN")
        secret = os.getenv("WEBHOOK_SECRET")

        if not token or not secret:
            self.send_error(500, "Bot environment variables are missing")
            return

        if self.headers.get("X-Telegram-Bot-Api-Secret-Token") != secret:
            self.send_error(403, "Invalid webhook secret")
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            update_data = json.loads(self.rfile.read(length))
            asyncio.run(process_update(token, update_data))

            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")
        except (ValueError, json.JSONDecodeError):
            self.send_error(400, "Invalid JSON")
        except Exception:
            logger.exception("Ошибка обработки webhook")
            self.send_error(500, "Could not process update")