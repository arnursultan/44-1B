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


def contact_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Отправить мой контакт", request_contact=True)],
            [KeyboardButton(text="Отмена")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


@dp.message(CommandStart())
async def start(message: Message, command: CommandObject):
    if command.args == "apply":
        await message.answer(
            "Чтобы оставить заявку, нажмите кнопку и отправьте свой контакт.",
            reply_markup=contact_keyboard(),
        )
    elif command.args == "course":
        await message.answer(
            "Курс Python для начинающих 🐍\n\n"
            "• Основы Python\n"
            "• Практические задания\n"
            "• Учебный проект\n"
            "• Онлайн-формат\n\n"
            "Для записи нажмите /apply."
        )
    else:
        await message.answer(
            "Привет! Я бот курса Python.\n"
            "Узнать о курсе: /course\n"
            "Записаться: /apply"
        )


@dp.message(Command("course"))
async def course_info(message: Message):
    await message.answer(
        "Курс Python для начинающих 🐍\n\n"
        "• Основы Python\n"
        "• Практические задания\n"
        "• Учебный проект\n"
        "• Онлайн-формат"
    )


@dp.message(Command("apply"))
async def apply(message: Message):
    await message.answer(
        "Чтобы оставить заявку, нажмите кнопку и отправьте свой контакт.",
        reply_markup=contact_keyboard(),
    )


@dp.message(F.contact)
async def receive_contact(message: Message):
    contact = message.contact

    if contact.user_id != message.from_user.id:
        await message.answer(
            "Пожалуйста, отправьте именно свой контакт кнопкой ниже.",
            reply_markup=contact_keyboard(),
        )
        return

    await message.answer(
        "Спасибо! Заявка принята. Мы свяжемся с вами.",
        reply_markup=ReplyKeyboardRemove(),
    )


@dp.message(F.text == "Отмена")
async def cancel_application(message: Message):
    await message.answer(
        "Запись отменена.",
        reply_markup=ReplyKeyboardRemove(),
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

        token = os.environ.get("BOT_TOKEN")
        webhook_secret = os.environ.get("WEBHOOK_SECRET")

        if not token or not webhook_secret:
            self.send_error(500, "Bot environment variables are missing")
            return

        received_secret = self.headers.get(
            "X-Telegram-Bot-Api-Secret-Token"
        )
        if received_secret != webhook_secret:
            self.send_error(403, "Invalid webhook secret")
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            update_data = json.loads(self.rfile.read(content_length))

            asyncio.run(process_update(token, update_data))

            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")

        except (ValueError, json.JSONDecodeError):
            self.send_error(400, "Invalid JSON")
        except Exception:
            logging.exception("Webhook processing failed")
            self.send_error(500, "Could not process update")