import asyncio
import os
import sys
from pathlib import Path

from aiohttp import web
from pyrogram import Client, filters
from pyrogram.types import CallbackQuery, Message

ROOT_DIR = Path(__file__).resolve().parent
PARENT_DIR = ROOT_DIR.parent
for p in (str(ROOT_DIR), str(PARENT_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import config
from handlers.account import register_add_account_handlers
from string_session import register_string_session_handlers
from ui_menus import (
    build_accounts_page,
    fsub_keyboard,
    fsub_text,
    guide_text,
    help_keyboard,
    start_caption,
    start_keyboard,
    userbot_full_help_text,
)

API_ID = int(config.API_ID)
API_HASH = config.API_HASH
BOT_TOKEN = config.BOT_TOKEN

app = Client(
    name="NovaUserbotManager",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
)

# Register Add Account & String Session handlers
register_add_account_handlers(app)
register_string_session_handlers(app)


async def start_health_server():
    app_web = web.Application()
    app_web.router.add_get("/", lambda req: web.Response(text="OK"))
    app_web.router.add_get("/health", lambda req: web.Response(text="OK"))

    runner = web.AppRunner(app_web)
    await runner.setup()
    port = int(os.environ.get("PORT", config.PORT or 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()


async def send_start_message(target: Message, edit: bool = False):
    photo = (getattr(config, "START_IMG", "") or "").strip()
    caption = start_caption()
    markup = start_keyboard()

    if edit:
        if photo and target.photo:
            await target.edit_caption(caption=caption, reply_markup=markup)
        else:
            await target.edit_text(text=caption, reply_markup=markup)
        return

    if photo:
        try:
            await target.reply_photo(photo=photo, caption=caption, reply_markup=markup)
            return
        except Exception:
            pass

    await target.reply_text(text=caption, reply_markup=markup)


@app.on_message(filters.private & filters.command("start"))
async def cmd_start(client: Client, message: Message):
    await send_start_message(message, edit=False)


@app.on_callback_query(filters.regex("^back_start$"))
async def cb_back_start(client: Client, cb: CallbackQuery):
    await send_start_message(cb.message, edit=True)


@app.on_callback_query(filters.regex("^open_help_p(\\d+)$"))
async def cb_open_help(client: Client, cb: CallbackQuery):
    page = int(cb.matches[0].group(1))
    if cb.message.photo:
        await cb.message.edit_caption(
            caption=userbot_full_help_text(),
            reply_markup=help_keyboard(page=page),
        )
    else:
        await cb.message.edit_text(
            text=userbot_full_help_text(),
            reply_markup=help_keyboard(page=page),
        )


@app.on_callback_query(filters.regex("^open_guide$"))
async def cb_open_guide(client: Client, cb: CallbackQuery):
    if cb.message.photo:
        await cb.message.edit_caption(
            caption=guide_text(),
            reply_markup=start_keyboard(),
        )
    else:
        await cb.message.edit_text(
            text=guide_text(),
            reply_markup=start_keyboard(),
        )


@app.on_message(filters.private & filters.command("fsub"))
async def cmd_fsub(client: Client, message: Message):
    await message.reply_text(
        fsub_text(),
        reply_markup=fsub_keyboard(),
    )


@app.on_callback_query(filters.regex("^fsub_verify$"))
async def cb_fsub_verify(client: Client, cb: CallbackQuery):
    await cb.answer("Verified!", show_alert=False)
    await send_start_message(cb.message, edit=True)


@app.on_message(filters.private & filters.command("account_list"))
async def cmd_account_list(client: Client, message: Message):
    text, markup = await build_accounts_page(0)
    await message.reply_text(text, reply_markup=markup)


@app.on_callback_query(filters.regex("^acc_page_(\\d+)$"))
async def cb_acc_page(client: Client, cb: CallbackQuery):
    page = int(cb.matches[0].group(1))
    text, markup = await build_accounts_page(page)
    if cb.message.photo:
        await cb.message.edit_caption(caption=text, reply_markup=markup)
    else:
        await cb.message.edit_text(text=text, reply_markup=markup)


async def main():
    if not API_ID or not API_HASH or not BOT_TOKEN:
        raise RuntimeError("Set API_ID, API_HASH, and BOT_TOKEN environment variables before starting.")
    await start_health_server()
    await app.start()
    print("Userid_bot started...")
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
