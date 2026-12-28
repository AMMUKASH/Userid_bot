import asyncio
import os
import sys
from pathlib import Path

from aiohttp import web
from pyrogram import Client, filters
from pyrogram.types import Message

ROOT_DIR = Path(__file__).resolve().parent
PARENT_DIR = ROOT_DIR.parent
for p in (str(ROOT_DIR), str(PARENT_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import config

API_ID = int(config.API_ID or 0)
API_HASH = (config.API_HASH or "").strip()
BOT_TOKEN = (config.BOT_TOKEN or "").strip()

app = Client(
    name="NovaUserbotManager",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
)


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


@app.on_message(filters.command("start"))
async def cmd_start_diag(client: Client, message: Message):
    print(f"DIAG /start chat={message.chat.id} user={message.from_user.id}", flush=True)
    await message.reply_text("ALIVE: polling working.")


async def main():
    if not API_ID or not API_HASH or not BOT_TOKEN:
        raise RuntimeError("Set API_ID, API_HASH, and BOT_TOKEN environment variables before starting.")
    await start_health_server()
    await app.start()
    me = await app.get_me()
    print(f"Userid_bot started as @{me.username} ({me.id})...", flush=True)
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
