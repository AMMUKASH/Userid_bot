import asyncio
import os
import sys
from pathlib import Path

from aiohttp import web
from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.errors import AuthKeyDuplicated
from pyrogram.types import CallbackQuery, Message

ROOT_DIR = Path(__file__).resolve().parent
PARENT_DIR = ROOT_DIR.parent
for p in (str(ROOT_DIR), str(PARENT_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import config
from database import ACTIVE_CLIENTS, get_all_accounts, mark_account_invalid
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
from userbot_handlers import attach_all_userbot_handlers, register_add_account_handlers

API_ID = int(config.API_ID or 0)
API_HASH = (config.API_HASH or "").strip()
BOT_TOKEN = (config.BOT_TOKEN or "").strip()

app = Client(
    name="NovaUserbotManager",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
    parse_mode=ParseMode.HTML,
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
    print(f"Health server listening on 0.0.0.0:{port}", flush=True)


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
        except Exception as e:
            print(f"WARN reply_photo failed, falling back to text: {type(e).__name__}: {e}", flush=True)

    await target.reply_text(text=caption, reply_markup=markup)


@app.on_message(filters.private & filters.command("start"), group=-1)
async def cmd_start_debug(client: Client, message: Message):
    uid = message.from_user.id if message.from_user else None
    print(f"PING /start received: chat={message.chat.id} user={uid}", flush=True)
    message.continue_propagation()


@app.on_message(filters.private & filters.command("start"))
async def cmd_start(client: Client, message: Message):
    try:
        await send_start_message(message, edit=False)
    except Exception as e:
        print(f"ERROR /start: {type(e).__name__}: {e}", flush=True)
        try:
            await message.reply_text("Start menu load karne mein error aaya, Render logs check karo.")
        except Exception:
            pass


@app.on_callback_query(filters.regex("^back_start$"))
async def cb_back_start(client: Client, cb: CallbackQuery):
    try:
        await send_start_message(cb.message, edit=True)
        await cb.answer()
    except Exception as e:
        print(f"ERROR back_start: {type(e).__name__}: {e}", flush=True)
        await cb.answer("Error", show_alert=False)


@app.on_callback_query(filters.regex("^open_help_p(\\d+)$"))
async def cb_open_help(client: Client, cb: CallbackQuery):
    try:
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
        await cb.answer()
    except Exception as e:
        print(f"ERROR open_help: {type(e).__name__}: {e}", flush=True)
        await cb.answer("Error", show_alert=False)


@app.on_callback_query(filters.regex("^open_guide$"))
async def cb_open_guide(client: Client, cb: CallbackQuery):
    try:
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
        await cb.answer()
    except Exception as e:
        print(f"ERROR open_guide: {type(e).__name__}: {e}", flush=True)
        await cb.answer("Error", show_alert=False)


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
    await cb.answer()


async def restore_saved_userbots():
    await asyncio.sleep(3)
    try:
        accounts = await get_all_accounts()
    except Exception as e:
        print(f"WARN could not load saved accounts: {type(e).__name__}: {e}", flush=True)
        return

    for acc in accounts or []:
        if acc.get("status") == "invalid_session":
            continue
        session_str = (acc.get("session_string") or acc.get("string") or "").strip()
        if not session_str:
            continue
        user_id = acc.get("user_id") or acc.get("owner_id") or "restored"
        if user_id in ACTIVE_CLIENTS:
            continue
        try:
            ub = Client(
                name=f"ub_restore_{user_id}",
                api_id=API_ID,
                api_hash=API_HASH,
                session_string=session_str,
                in_memory=True,
                parse_mode=ParseMode.HTML,
            )
            await ub.start()
            me = await ub.get_me()
            ACTIVE_CLIENTS[me.id] = ub
            attach_all_userbot_handlers(ub)
            print(f"Restored userbot: {me.id}", flush=True)
            await asyncio.sleep(0.5)
        except AuthKeyDuplicated as e:
            print(f"WARN invalid session (AuthKeyDuplicated) for {user_id}: {e}", flush=True)
            acc_id = acc.get("_id")
            if acc_id is not None:
                try:
                    await mark_account_invalid(acc_id, "AuthKeyDuplicated")
                except Exception:
                    pass
        except Exception as e:
            print(f"WARN failed to restore account {user_id}: {type(e).__name__}: {e}", flush=True)


async def main():
    if not API_ID or not API_HASH or not BOT_TOKEN:
        raise RuntimeError("Set API_ID, API_HASH, and BOT_TOKEN environment variables before starting.")
    await start_health_server()
    await app.start()
    me = await app.get_me()
    print(f"Userid_bot started as @{me.username} ({me.id})...", flush=True)
    # Temporarily skip restore to isolate /start polling:
    # asyncio.create_task(restore_saved_userbots())
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
