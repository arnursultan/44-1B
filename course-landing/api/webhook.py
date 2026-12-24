import asyncio
import json
import os
from http.server import BaseHTTPRequestHandler

from aiogram import Bot, Dispatcher
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import Message, Update
from pathlib import Path

dp = Dispatcher()

@dp.message(CommandStart())
async def start(message: Message, command: CommandObject):
    if command.args == "course":
        await message.answer(
            "Рады вашему интересу к курсу Python! 🐍\n"
            "Курс рассчитан на начинающих.\n"
            "Напишите /course, чтобы узнать подробности."
        )
        return

    await message.answer(
        "Привет! Я Бот курса Python.\n"
        "Напишите /course, дабы узнать о курсе."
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
        html = html_path.read_bytes()

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html)

    def do_POST(self):
        token = os.environ.get("BOT_TOKEN")
        webhook_secret  = os.environ.get("WEBHOOK_SECRET")

        if not token or not webhook_secret:
            self.send_error(500, "Конфиг сервера пуст")
            return

        received_secret = self.headers.get(
            "X-Telegram-Bot-Api-Secret-Token"
        )
        if received_secret != webhook_secret:
            self.send_error(403, "Невалидный вебхук ключ")
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            update_data = json.loads(self.rfile.read(content_length))

            asyncio.run(process_update(token, update_data))

            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")

        except (ValueError, json.JSONDecodeError):
            self.send_error(400, "Невалидный JSON")
        except Exception:
            self.send_error(500, "Не удалось обработать обнову")



