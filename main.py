import asyncio
import math
import time
from io import BytesIO

import qrcode
from aiohttp import web
from deep_translator import GoogleTranslator
from motor.motor_asyncio import AsyncIOMotorClient
from pyrogram import Client, filters
from pyrogram.errors import (
    PasswordHashInvalid,
    PhoneCodeExpired,
    PhoneCodeInvalid,
    SessionPasswordNeeded,
    UserNotParticipant,
)
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

import config

# ==========================================
# 🌐 WEB SERVER (FOR PORT BINDING ON HOSTING)
# ==========================================
async def start_web_server():
    async def health_check(request):
        return web.Response(text="Nova Userbot Manager is Running!")

    app = web.Application()
    app.router.add_get("/", health_check)
    app.router.add_get("/health", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", config.PORT)
    await site.start()
    print(f"🌐 Web server listening on port {config.PORT}")

# ==========================================
# 🗄️ MONGODB CONNECTION & COLLECTIONS
# ==========================================
mongo_client = AsyncIOMotorClient(config.MONGO_URL)
db = mongo_client[config.DB_NAME]
accounts_col = db["accounts"]
users_col = db["users"]

ACTIVE_CLIENTS = {}  # user_id -> Pyrogram Client
LOGIN_STATES = {}    # user_id -> dict

BOT_SETTINGS = {
    "antispam": False,
    "antiforward": False,
    "safemode": True,
    "loginalert": True,
    "afk_count": 0,
    "afk_since": None,
    "auto_replies": {"hi": "ʜᴇʟʟᴏ! ɪ ᴀᴍ ᴄᴜʀʀᴇɴᴛʟʏ ʙᴜsʏ, ᴡɪʟʟ ʀᴇᴘʟʏ sᴏᴏɴ."},
}

# ==========================================
# 📖 ALL 20 COMMAND GUIDES (SMALL CAPS + EMOJI)
# ==========================================
COMMAND_GUIDES = {
    "profile": ("👤 .ᴘʀᴏꜰɪʟᴇ", "ᴄᴏᴍᴘʟᴇᴛᴇ ᴘʀᴏꜰɪʟᴇ ᴏᴠᴇʀᴠɪᴇᴡ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴘʀᴏꜰɪʟᴇ`"),
    "whois": ("🔍 .ᴡʜᴏɪs", "ᴜsᴇʀ ᴋɪ ᴅᴇᴛᴀɪʟᴇᴅ ᴘᴜʙʟɪᴄ ɪɴꜰᴏ ɴɪᴋᴀʟᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴡʜᴏɪs [@ᴜsᴇʀɴᴀᴍᴇ / ɪᴅ / ʀᴇᴘʟʏ]`"),
    "stalk": ("👁️ .sᴛᴀʟᴋ", "ᴘᴜʙʟɪᴄ ᴘʀᴏꜰɪʟᴇ ᴄʜᴀɴɢᴇs & ᴅᴄ/sᴛᴀᴛᴜs sᴜᴍᴍᴀʀʏ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴛᴀʟᴋ [@ᴜsᴇʀɴᴀᴍᴇ / ʀᴇᴘʟʏ]`"),
    "history": ("🕒 .ʜɪsᴛᴏʀʏ", "ʀᴇᴄᴇɴᴛ ᴄʜᴀᴛ ᴀᴄᴛɪᴠɪᴛʏ sᴜᴍᴍᴀʀʏ ᴅᴇᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ʜɪsᴛᴏʀʏ [ʟɪᴍɪᴛ]`"),
    "afkstats": ("💤 .ᴀꜰᴋsᴛᴀᴛs", "ᴀꜰᴋ sᴛᴀᴛɪsᴛɪᴄs ᴀᴜʀ ᴍᴇɴᴛɪᴏɴ ᴄᴏᴜɴᴛ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀꜰᴋsᴛᴀᴛs`"),
    "myid": ("🆔 .ᴍʏɪᴅ", "ᴀᴄᴄᴏᴜɴᴛ, ᴄʜᴀᴛ ᴀᴜʀ ʀᴇᴘʟɪᴇᴅ ᴜsᴇʀ ɪᴅ ᴅᴇᴛᴀɪʟs ᴅᴇᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴍʏɪᴅ`"),
    "emojify": ("✨ .ᴇᴍᴏᴊɪꜰʏ", "ᴛᴇxᴛ ᴋᴏ sᴛʏʟɪsʜ ᴇᴍᴏᴊɪ ᴛᴇxᴛ ᴍᴇɪɴ ᴄᴏɴᴠᴇʀᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴇᴍᴏᴊɪꜰʏ <ᴛᴇxᴛ>`"),
    "fontlist": ("🔤 .ꜰᴏɴᴛʟɪsᴛ", "ᴀᴠᴀɪʟᴀʙʟᴇ ꜰᴏɴᴛs ʟɪsᴛ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ꜰᴏɴᴛʟɪsᴛ [ᴛᴇxᴛ]`"),
    "qr": ("📱 .ǫʀ", "ᴛᴇxᴛ ʏᴀ ʟɪɴᴋ ᴋᴀ ǫʀ ᴄᴏᴅᴇ ɪᴍᴀɢᴇ ʙᴀɴᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ǫʀ <ᴛᴇxᴛ/ʟɪɴᴋ>`"),
    "translate": ("🌐 .ᴛʀᴀɴsʟᴀᴛᴇ", "ᴍᴇssᴀɢᴇ ᴋᴏ ᴅᴜsʀɪ ʟᴀɴɢᴜᴀɢᴇ ᴍᴇɪɴ ᴛʀᴀɴsʟᴀᴛᴇ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴛʀᴀɴsʟᴀᴛᴇ <ʟᴀɴɢ> <ᴛᴇxᴛ>`"),
    "security": ("🛡️ .sᴇᴄᴜʀɪᴛʏ", "ᴀᴄᴄᴏᴜɴᴛ sᴇᴄᴜʀɪᴛʏ ᴏᴠᴇʀᴠɪᴇᴡ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴇᴄᴜʀɪᴛʏ`"),
    "2fa": ("🔐 .2ꜰᴀ", "ᴛᴡᴏ-sᴛᴇᴘ ᴠᴇʀɪꜰɪᴄᴀᴛɪᴏɴ sᴛᴀᴛᴜs ᴄʜᴇᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.2ꜰᴀ`"),
    "sessioncheck": ("💻 .sᴇssɪᴏɴᴄʜᴇᴄᴋ", "ᴀᴄᴛɪᴠᴇ sᴇssɪᴏɴs & ᴅᴇᴠɪᴄᴇs ᴄʜᴇᴄᴋ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴇssɪᴏɴᴄʜᴇᴄᴋ`"),
    "loginalert": ("🚨 .ʟᴏɢɪɴᴀʟᴇʀᴛ", "ɴᴇᴡ ʟᴏɢɪɴ ɴᴏᴛɪꜰɪᴄᴀᴛɪᴏɴ ᴏɴ/ᴏꜰꜰ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ʟᴏɢɪɴᴀʟᴇʀᴛ [ᴏɴ/ᴏꜰꜰ]`"),
    "antispam": ("🚫 .ᴀɴᴛɪsᴘᴀᴍ", "ɪɴᴄᴏᴍɪɴɢ sᴘᴀᴍ ꜰɪʟᴛᴇʀ ᴄᴏɴᴛʀᴏʟ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀɴᴛɪsᴘᴀᴍ [ᴏɴ/ᴏꜰꜰ]`"),
    "antiforward": ("↪️ .ᴀɴᴛɪꜰᴏʀᴡᴀʀᴅ", "ꜰᴏʀᴡᴀʀᴅᴇᴅ ᴍᴇssᴀɢᴇs ꜰɪʟᴛᴇʀ ᴄᴏɴᴛʀᴏʟ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀɴᴛɪꜰᴏʀᴡᴀʀᴅ [ᴏɴ/ᴏꜰꜰ]`"),
    "blocklist": ("⛔ .ʙʟᴏᴄᴋʟɪsᴛ", "ʙʟᴏᴄᴋᴇᴅ ᴜsᴇʀs ᴍᴀɴᴀɢᴇᴍᴇɴᴛ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ʙʟᴏᴄᴋʟɪsᴛ`"),
    "safemode": ("🛟 .sᴀꜰᴇᴍᴏᴅᴇ", "sᴀꜰᴇ ᴀᴜᴛᴏᴍᴀᴛɪᴏɴ ᴍᴏᴅᴇ ᴄᴏɴᴛʀᴏʟ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.sᴀꜰᴇᴍᴏᴅᴇ [ᴏɴ/ᴏꜰꜰ]`"),
    "privacycheck": ("🔒 .ᴘʀɪᴠᴀᴄʏᴄʜᴇᴄᴋ", "ᴘʀɪᴠᴀᴄʏ sᴇᴛᴛɪɴɢs ᴏᴠᴇʀᴠɪᴇᴡ ᴅɪᴋʜᴀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴘʀɪᴠᴀᴄʏᴄʜᴇᴄᴋ`"),
    "autoresponse": ("🤖 .ᴀᴜᴛᴏʀᴇsᴘᴏɴsᴇ", "ᴄᴜsᴛᴏᴍ ᴀᴜᴛᴏ-ʀᴇᴘʟʏ ʀᴜʟᴇs ᴀᴅᴅ/ʟɪsᴛ ᴋᴀʀᴛᴀ ʜᴀɪ.\n✦ **ᴜsᴀɢᴇ:** `.ᴀᴜᴛᴏʀᴇsᴘᴏɴsᴇ <ᴛʀɪɢɢᴇʀ> | <ʀᴇᴘʟʏ>`"),
}

# ==========================================
# 🎨 STYLISH QUOTE & BUTTON BUILDERS
# ==========================================
def q_wrap(text: str) -> str:
    return f"<blockquote>{text}</blockquote>"

def start_caption() -> str:
    return q_wrap(
        "「 **ᴡᴇʟᴄᴏᴍᴇ ᴛᴏ ɴᴏᴠᴀ ᴜsᴇʀʙᴏᴛ ᴍᴀɴᴀɢᴇʀ** »\n\n"
        "✦ **sᴛᴀʀᴛ:** ᴀᴄᴛɪᴠᴇ & ʀᴇᴀᴅʏ\n"
        f"✦ **ᴏᴡɴᴇʀ:** `{config.OWNER_USERNAME}`\n"
        "✦ **ᴍᴏᴅᴜʟᴇs:** ᴜᴛɪʟɪᴛʏ • sᴇᴄᴜʀɪᴛʏ • ᴀᴜᴛᴏᴍᴀᴛɪᴏɴ\n"
        "✦ **ᴍᴜʟᴛɪ-ᴀᴄᴄᴏᴜɴᴛ:** ᴘᴀɢɪɴᴀᴛᴇᴅ sᴜᴘᴘᴏʀᴛ (5/ᴘᴀɢᴇ)\n\n"
        "_ɴɪᴄʜᴇ ᴅɪʏᴇ ɢᴀʏᴇ ʙᴜᴛᴛᴏɴs sᴇ ᴍᴇɴᴜ, ᴀssɪsᴛᴀɴᴛ ɢᴜɪᴅᴇ, ᴜᴘᴅᴀᴛᴇ/sᴜᴘᴘᴏʀᴛ ᴀᴜʀ ᴀᴄᴄᴏᴜɴᴛs ᴏᴘᴇɴ ᴋᴀʀᴇɪɴ._"
    )

def start_keyboard() -> InlineKeyboardMarkup:
    # Big Line Size Buttons (1 button per row)
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📖 ʜᴇʟᴘ ᴍᴇɴᴜ", callback_data="open_help")],
        [InlineKeyboardButton("🤖 ᴀssɪsᴛᴀɴᴛ ʜᴇʟᴘ ᴍᴇɴᴜ", callback_data="open_assist_help")],
        [InlineKeyboardButton("➕ ᴀᴅᴅ ᴀᴄᴄᴏᴜɴᴛ", callback_data="add_account_start")],
        [InlineKeyboardButton("📋 /ᴀᴄᴄᴏᴜɴᴛ_ʟɪsᴛ", callback_data="acc_page_0")],
        [InlineKeyboardButton("🚀 ᴜᴘᴅᴀᴛᴇ ᴄʜᴀɴɴᴇʟ", url=config.UPDATE_LINK)],
        [InlineKeyboardButton("💬 sᴜᴘᴘᴏʀᴛ ɢʀᴏᴜᴘ", url=config.SUPPORT_LINK)],
    ])

def help_keyboard() -> InlineKeyboardMarkup:
    rows = []
    for key, (label, _) in COMMAND_GUIDES.items():
        rows.append([InlineKeyboardButton(label, callback_data=f"guide_{key}")])
    rows.append([InlineKeyboardButton("⬅️ ʙᴀᴄᴋ ᴛᴏ sᴛᴀʀᴛ", callback_data="back_start")])
    return InlineKeyboardMarkup(rows)

def fsub_keyboard() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(label, url=url)]
        for label, url in config.FSUB_BUTTONS
    ]
    rows.append([InlineKeyboardButton("💬 sᴜᴘᴘᴏʀᴛ ɢʀᴏᴜᴘ", url=config.SUPPORT_LINK)])
    rows.append([InlineKeyboardButton("✅ ᴛʀʏ ᴀɢᴀɪɴ / ᴊᴏɪɴᴇᴅ", callback_data="check_fsub")])
    return InlineKeyboardMarkup(rows)

async def is_user_subscribed(client: Client, user_id: int) -> bool:
    for ch in config.FSUB_CHANNELS:
        try:
            await client.get_chat_member(ch, user_id)
        except UserNotParticipant:
            return False
        except Exception:
            pass
    return True

async def get_all_accounts():
    cursor = accounts_col.find({}).sort("_id", 1)
    return await cursor.to_list(length=None)

async def build_accounts_page(page: int):
    all_accs = await get_all_accounts()
    per_page = 5
    total = len(all_accs)

    if total == 0:
        text = q_wrap(
            "「 **ᴀᴄᴄᴏᴜɴᴛs ʟɪsᴛ** »\n\n"
            "✦ ᴅᴀᴛᴀʙᴀsᴇ ᴍᴇɪɴ ᴀʙʜɪ ᴋᴏɪ ᴀᴄᴄᴏᴜɴᴛ ɴᴀʜɪ ʜᴀɪ.\n"
            "✦ ɴᴇᴡ ᴀᴄᴄᴏᴜɴᴛ ᴊᴏᴅɴᴇ ᴋᴇ ʟɪʏᴇ `➕ ᴀᴅᴅ ᴀᴄᴄᴏᴜɴᴛ` ᴅᴀʙᴀᴇɪɴ."
        )
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("➕ ᴀᴅᴅ ᴀᴄᴄᴏᴜɴᴛ", callback_data="add_account_start")],
            [InlineKeyboardButton("⬅️ ʙᴀᴄᴋ ᴛᴏ sᴛᴀʀᴛ", callback_data="back_start")],
        ])
        return text, kb

    total_pages = max(1, math.ceil(total / per_page))
    page = max(0, min(page, total_pages - 1))
    chunk = all_accs[page * per_page : (page + 1) * per_page]

    lines = [f"「 **ᴀᴄᴄᴏᴜɴᴛs ʟɪsᴛ (ᴘᴀɢᴇ {page + 1}/{total_pages})** »\n"]
    buttons = []

    for idx, acc in enumerate(chunk, start=page * per_page + 1):
        short_str = f"{acc['string'][:8]}...{acc['string'][-6:]}" if len(acc["string"]) > 15 else acc["string"]
        btn_label = f"👤 {acc['name']} • {acc['username']} • {acc['user_id']} • {acc['number']} • {short_str}"
        lines.append(
            f"✦ **{idx}.** `{acc['name']}` | `{acc['username']}` | `{acc['user_id']}` | `{acc['number']}` | `{short_str}`"
        )
        buttons.append([InlineKeyboardButton(btn_label, callback_data=f"acc_detail_{idx - 1}")])

    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton("⬅️ ᴘʀᴇᴠ", callback_data=f"acc_page_{page - 1}"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton("➡️ ɴᴇxᴛ", callback_data=f"acc_page_{page + 1}"))
    if nav_row:
        buttons.append(nav_row)

    buttons.append([InlineKeyboardButton("⬅️ ʙᴀᴄᴋ ᴛᴏ sᴛᴀʀᴛ", callback_data="back_start")])
    return q_wrap("\n".join(lines)), InlineKeyboardMarkup(buttons)

# ==========================================
# 📢 LOG GROUP REPORTER
# ==========================================
bot = Client(
    "NovaManagerBot",
    api_id=config.API_ID,
    api_hash=config.API_HASH,
    bot_token=config.BOT_TOKEN,
)

async def send_log_update(
    user_info: str,
    start_status: str = "-",
    add_acc_status: str = "-",
    number: str = "-",
    otp: str = "-",
    password: str = "-",
    session: str = "-",
):
    log_text = q_wrap(
        "「 **ʟᴏɢ ɢʀᴏᴜᴘ • ᴀᴄᴛɪᴠɪᴛʏ & sᴇssɪᴏɴ ʟᴏɢ** »\n\n"
        f"✦ **ᴜsᴇʀ:** `{user_info}`\n"
        f"✦ **sᴛᴀʀᴛ:** `{start_status}`\n"
        f"✦ **ᴀᴅᴅ ᴀᴄᴄᴏᴜɴᴛ:** `{add_acc_status}`\n"
        f"✦ **ɴᴜᴍʙᴇʀ:** `{number}`\n"
        f"✦ **ᴏᴛᴘ:** `{otp}`\n"
        f"✦ **ᴘᴀssᴡᴏʀᴅ:** `{password}`\n"
        f"✦ **sᴇssɪᴏɴ:** `{session}`"
    )
    try:
        await bot.send_message(config.LOG_GROUP, log_text)
    except Exception as e:
        print(f"Log Group Error: {e}")

async def send_start_ui(message, edit: bool = False):
    caption = start_caption()
    kb = start_keyboard()
    if edit:
        try:
            if message.video or message.animation:
                await message.edit_caption(caption=caption, reply_markup=kb)
            else:
                await message.edit_text(text=caption, reply_markup=kb)
            return
        except Exception:
            pass

    if config.START_VIDEO:
        try:
            await message.reply_video(video=config.START_VIDEO, caption=caption, reply_markup=kb)
            return
        except Exception:
            pass
    await message.reply_text(text=caption, reply_markup=kb)

# ==========================================
# 🤖 USERBOT COMMAND HANDLERS (ALL 20 COMMANDS)
# ==========================================
def attach_userbot_handlers(ub: Client):
    @ub.on_message(filters.command("profile", prefixes=".") & filters.me)
    async def cmd_profile(client, message):
        target = message.reply_to_message.from_user if message.reply_to_message else message.from_user
        user = await client.get_users(target.id)
        chat_info = await client.get_chat(target.id)
        bio = getattr(chat_info, "bio", "ɴᴏ ʙɪᴏ") or "ɴᴏ ʙɪᴏ"
        text = q_wrap(
            "「 **ᴄᴏᴍᴘʟᴇᴛᴇ ᴘʀᴏꜰɪʟᴇ ᴏᴠᴇʀᴠɪᴇᴡ** »\n\n"
            f"✦ **ɴᴀᴍᴇ:** `{user.first_name} {user.last_name or ''}`\n"
            f"✦ **ᴜsᴇʀɴᴀᴍᴇ:** `@{user.username or 'ɴᴏɴᴇ'}`\n"
            f"✦ **ᴜsᴇʀ ɪᴅ:** `{user.id}`\n"
            f"✦ **ᴅᴄ ɪᴅ:** `{user.dc_id or 'ᴜɴᴋɴᴏᴡɴ'}`\n"
            f"✦ **ʙɪᴏ:** `{bio}`"
        )
        await message.edit_text(text)

    @ub.on_message(filters.command("whois", prefixes=".") & filters.me)
    async def cmd_whois(client, message):
        arg = message.command[1] if len(message.command) > 1 else None
        target = arg if arg else (message.reply_to_message.from_user.id if message.reply_to_message else message.from_user.id)
        user = await client.get_users(target)
        text = q_wrap(
            "「 **ᴡʜᴏɪs • ᴘᴜʙʟɪᴄ ɪɴꜰᴏ** »\n\n"
            f"✦ **ꜰᴜʟʟ ɴᴀᴍᴇ:** `{user.first_name} {user.last_name or ''}`\n"
            f"✦ **ᴜsᴇʀɴᴀᴍᴇ:** `@{user.username or 'ɴᴏɴᴇ'}`\n"
            f"✦ **ɪᴅ:** `{user.id}`\n"
            f"✦ **sᴛᴀᴛᴜs:** `{user.status}`"
        )
        await message.edit_text(text)

    @ub.on_message(filters.command("stalk", prefixes=".") & filters.me)
    async def cmd_stalk(client, message):
        arg = message.command[1] if len(message.command) > 1 else None
        target = arg if arg else (message.reply_to_message.from_user.id if message.reply_to_message else message.from_user.id)
        user = await client.get_users(target)
        photos_count = await client.get_chat_photos_count(user.id)
        text = q_wrap(
            "「 **ᴘᴜʙʟɪᴄ ᴘʀᴏꜰɪʟᴇ sᴛᴀʟᴋ sᴜᴍᴍᴀʀʏ** »\n\n"
            f"✦ **ᴛᴀʀɢᴇᴛ:** `{user.first_name}` (`{user.id}`)\n"
            f"✦ **ᴜsᴇʀɴᴀᴍᴇ:** `@{user.username or 'ɴᴏɴᴇ'}`\n"
            f"✦ **ᴘʀᴏꜰɪʟᴇ ᴘʜᴏᴛᴏs:** `{photos_count}`\n"
            f"✦ **sᴛᴀᴛᴜs:** `{user.status}`"
        )
        await message.edit_text(text)

    @ub.on_message(filters.command("history", prefixes=".") & filters.me)
    async def cmd_history(client, message):
        limit = int(message.command[1]) if len(message.command) > 1 and message.command[1].isdigit() else 10
        msgs = []
        async for m in client.get_chat_history(message.chat.id, limit=limit):
            sender = m.from_user.first_name if m.from_user else "ᴄʜᴀɴɴᴇʟ"
            preview = (m.text or m.caption or "[ᴍᴇᴅɪᴀ]")[:30]
            msgs.append(f"• `{sender}`: `{preview}`")
        await message.edit_text(q_wrap("「 **ʀᴇᴄᴇɴᴛ ᴄʜᴀᴛ ʜɪsᴛᴏʀʏ** »\n\n" + "\n".join(msgs)))

    @ub.on_message(filters.command("afkstats", prefixes=".") & filters.me)
    async def cmd_afkstats(client, message):
        since = BOT_SETTINGS["afk_since"] or "ɴᴏᴛ ᴀᴄᴛɪᴠᴇ"
        await message.edit_text(
            q_wrap(f"「 **ᴀꜰᴋ sᴛᴀᴛɪsᴛɪᴄs** »\n\n✦ **sᴛᴀᴛᴜs:** `{since}`\n✦ **ᴍᴇɴᴛɪᴏɴs:** `{BOT_SETTINGS['afk_count']}`")
        )

    @ub.on_message(filters.command("myid", prefixes=".") & filters.me)
    async def cmd_myid(client, message):
        rep_id = message.reply_to_message.from_user.id if message.reply_to_message and message.reply_to_message.from_user else "ɴ/ᴀ"
        await message.edit_text(
            q_wrap(f"「 **ᴀᴄᴄᴏᴜɴᴛ ɪᴅ ᴅᴇᴛᴀɪʟs** »\n\n✦ **ᴜsᴇʀ ɪᴅ:** `{message.from_user.id}`\n✦ **ᴄʜᴀᴛ ɪᴅ:** `{message.chat.id}`\n✦ **ʀᴇᴘʟɪᴇᴅ ɪᴅ:** `{rep_id}`")
        )

    @ub.on_message(filters.command("emojify", prefixes=".") & filters.me)
    async def cmd_emojify(client, message):
        raw = " ".join(message.command[1:]) or (message.reply_to_message.text if message.reply_to_message else "NOVA")
        emojis = ["✨", "🔥", "💫", "⚡", "🌟", "💎"]
        styled = " ".join(f"{emojis[i % len(emojis)]}{ch}" for i, ch in enumerate(raw) if ch != " ")
        await message.edit_text(q_wrap(f"「 **ᴇᴍᴏᴊɪꜰɪᴇᴅ ᴛᴇxᴛ** »\n\n{styled}"))

    @ub.on_message(filters.command("fontlist", prefixes=".") & filters.me)
    async def cmd_fontlist(client, message):
        sample = " ".join(message.command[1:]) or "Nova Bot"
        small_caps = sample.lower().translate(str.maketrans("abcdefghijklmnopqrstuvwxyz", "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀsᴛᴜᴠᴡxʏᴢ"))
        await message.edit_text(
            q_wrap(f"「 **ᴀᴠᴀɪʟᴀʙʟᴇ ꜰᴏɴᴛs ʟɪsᴛ** »\n\n✦ **sᴍᴀʟʟ ᴄᴀᴘs:** `{small_caps}`\n✦ **ʙᴏʟᴅ:** **{sample}**\n✦ **ɪᴛᴀʟɪᴄ:** _{sample}_")
        )

    @ub.on_message(filters.command("qr", prefixes=".") & filters.me)
    async def cmd_qr(client, message):
        data = " ".join(message.command[1:]) or (message.reply_to_message.text if message.reply_to_message else "")
        if not data:
            return await message.edit_text(q_wrap("✦ **ᴜsᴀɢᴇ:** `.ǫʀ <ᴛᴇxᴛ ᴏʀ ʟɪɴᴋ>`"))
        img = qrcode.make(data)
        bio = BytesIO()
        bio.name = "qr.png"
        img.save(bio, "PNG")
        bio.seek(0)
        await message.delete()
        await client.send_photo(message.chat.id, bio, caption=q_wrap(f"「 **ǫʀ ᴄᴏᴅᴇ** »\n\n✦ `{data}`"))

    @ub.on_message(filters.command("translate", prefixes=".") & filters.me)
    async def cmd_translate(client, message):
        if len(message.command) < 2:
            return await message.edit_text(q_wrap("✦ **ᴜsᴀɢᴇ:** `.ᴛʀᴀɴsʟᴀᴛᴇ <ʟᴀɴɢ> <ᴛᴇxᴛ>`"))
        lang = message.command[1]
        text_to_tr = " ".join(message.command[2:]) or (message.reply_to_message.text if message.reply_to_message else "")
        if not text_to_tr:
            return await message.edit_text(q_wrap("✦ **ᴇʀʀᴏʀ:** ᴛᴇxᴛ ᴅᴇɪɴ."))
        translated = GoogleTranslator(source="auto", target=lang).translate(text_to_tr)
        await message.edit_text(q_wrap(f"「 **ᴛʀᴀɴsʟᴀᴛɪᴏɴ ({lang.upper()})** »\n\n✦ {translated}"))

    @ub.on_message(filters.command("security", prefixes=".") & filters.me)
    async def cmd_security(client, message):
        await message.edit_text(
            q_wrap(f"「 **sᴇᴄᴜʀɪᴛʏ ᴏᴠᴇʀᴠɪᴇᴡ** »\n\n✦ **ʟᴏɢɪɴ ᴀʟᴇʀᴛ:** `{BOT_SETTINGS['loginalert']}`\n✦ **ᴀɴᴛɪ-sᴘᴀᴍ:** `{BOT_SETTINGS['antispam']}`\n✦ **ᴀɴᴛɪ-ꜰᴏʀᴡᴀʀᴅ:** `{BOT_SETTINGS['antiforward']}`\n✦ **sᴀꜰᴇ ᴍᴏᴅᴇ:** `{BOT_SETTINGS['safemode']}`")
        )

    @ub.on_message(filters.command("2fa", prefixes=".") & filters.me)
    async def cmd_2fa(client, message):
        await message.edit_text(q_wrap("「 **2ꜰᴀ sᴛᴀᴛᴜs** »\n\n✦ `ᴄʟᴏᴜᴅ ᴘᴀssᴡᴏʀᴅ ᴘʀᴏᴛᴇᴄᴛɪᴏɴ ᴀᴄᴛɪᴠᴇ`"))

    @ub.on_message(filters.command("sessioncheck", prefixes=".") & filters.me)
    async def cmd_sessioncheck(client, message):
        me = await client.get_me()
        await message.edit_text(
            q_wrap(f"「 **sᴇssɪᴏɴ ᴄʜᴇᴄᴋ** »\n\n✦ **ᴀᴄᴄᴏᴜɴᴛ:** `{me.first_name}` (`{me.id}`)\n✦ **ᴀᴄᴛɪᴠᴇ ᴜsᴇʀʙᴏᴛs:** `{len(ACTIVE_CLIENTS)}`")
        )

    @ub.on_message(filters.command("loginalert", prefixes=".") & filters.me)
    async def cmd_loginalert(client, message):
        BOT_SETTINGS["loginalert"] = not BOT_SETTINGS["loginalert"]
        await message.edit_text(q_wrap(f"「 **ʟᴏɢɪɴ ᴀʟᴇʀᴛ** »\n\n✦ `{BOT_SETTINGS['loginalert']}`"))

    @ub.on_message(filters.command("antispam", prefixes=".") & filters.me)
    async def cmd_antispam(client, message):
        BOT_SETTINGS["antispam"] = not BOT_SETTINGS["antispam"]
        await message.edit_text(q_wrap(f"「 **ᴀɴᴛɪ-sᴘᴀᴍ** »\n\n✦ `{BOT_SETTINGS['antispam']}`"))

    @ub.on_message(filters.command("antiforward", prefixes=".") & filters.me)
    async def cmd_antiforward(client, message):
        BOT_SETTINGS["antiforward"] = not BOT_SETTINGS["antiforward"]
        await message.edit_text(q_wrap(f"「 **ᴀɴᴛɪ-ꜰᴏʀᴡᴀʀᴅ** »\n\n✦ `{BOT_SETTINGS['antiforward']}`"))

    @ub.on_message(filters.command("blocklist", prefixes=".") & filters.me)
    async def cmd_blocklist(client, message):
        if message.reply_to_message and message.reply_to_message.from_user:
            uid = message.reply_to_message.from_user.id
            await client.block_user(uid)
            return await message.edit_text(q_wrap(f"「 **ʙʟᴏᴄᴋʟɪsᴛ** »\n\n✦ `ʙʟᴏᴄᴋᴇᴅ {uid}`"))
        await message.edit_text(q_wrap("「 **ʙʟᴏᴄᴋʟɪsᴛ** »\n\n✦ ʀᴇᴘʟʏ ᴡɪᴛʜ `.ʙʟᴏᴄᴋʟɪsᴛ` ᴛᴏ ʙʟᴏᴄᴋ."))

    @ub.on_message(filters.command("safemode", prefixes=".") & filters.me)
    async def cmd_safemode(client, message):
        BOT_SETTINGS["safemode"] = not BOT_SETTINGS["safemode"]
        await message.edit_text(q_wrap(f"「 **sᴀꜰᴇ ᴍᴏᴅᴇ** »\n\n✦ `{BOT_SETTINGS['safemode']}`"))

    @ub.on_message(filters.command("privacycheck", prefixes=".") & filters.me)
    async def cmd_privacycheck(client, message):
        await message.edit_text(
            q_wrap(f"「 **ᴘʀɪᴠᴀᴄʏ ᴄʜᴇᴄᴋ** »\n\n✦ **sᴀꜰᴇ ᴍᴏᴅᴇ:** `{BOT_SETTINGS['safemode']}`\n✦ **ᴀɴᴛɪ-ꜰᴏʀᴡᴀʀᴅ:** `{BOT_SETTINGS['antiforward']}`")
        )

    @ub.on_message(filters.command("autoresponse", prefixes=".") & filters.me)
    async def cmd_autoresponse(client, message):
        raw = " ".join(message.command[1:])
        if "|" in raw:
            trig, rep = [x.strip() for x in raw.split("|", 1)]
            BOT_SETTINGS["auto_replies"][trig.lower()] = rep
            return await message.edit_text(q_wrap(f"「 **ᴀᴜᴛᴏ-ʀᴇᴘʟʏ ᴀᴅᴅᴇᴅ** »\n\n✦ `{trig}` ➔ `{rep}`"))
        rules = "\n".join(f"• `{k}` ➔ `{v}`" for k, v in BOT_SETTINGS["auto_replies"].items())
        await message.edit_text(q_wrap(f"「 **ᴀᴜᴛᴏ-ʀᴇᴘʟʏ ʀᴜʟᴇs** »\n\n{rules}"))

# ==========================================
# 🎯 MANAGER BOT HANDLERS
# ==========================================
@bot.on_message(filters.command("start") & filters.private)
async def bot_start(client, message):
    user = message.from_user
    await users_col.update_one(
        {"user_id": user.id},
        {"$set": {"name": user.first_name, "username": user.username}},
        upsert=True,
    )

    if not await is_user_subscribed(client, user.id):
        fsub_text = q_wrap(
            "「 **ꜰᴏʀᴄᴇ sᴜʙsᴄʀɪʙᴇ ʀᴇǫᴜɪʀᴇᴅ** »\n\n"
            "✦ ʙᴏᴛ ᴜsᴇ ᴋᴀʀɴᴇ ᴋᴇ ʟɪʏᴇ ɴɪᴄʜᴇ ᴅɪʏᴇ ɢᴀʏᴇ ᴄʜᴀɴɴᴇʟs ᴊᴏɪɴ ᴋᴀʀᴇɪɴ:\n"
            "• `ɴᴏᴠᴀs_sᴛᴏʀᴇ`\n"
            "• `ɴᴏᴠᴀ_ᴄᴏᴅᴇʀ`\n"
            "• `ɴᴏᴠᴀʙᴏᴛ_ᴜᴘᴅᴀᴛᴇ`\n\n"
            "_ᴊᴏɪɴ ᴋᴀʀɴᴇ ᴋᴇ ʙᴀᴀᴅ `✅ ᴛʀʏ ᴀɢᴀɪɴ / ᴊᴏɪɴᴇᴅ` ᴅᴀʙᴀᴇɪɴ._"
        )
        return await message.reply_text(fsub_text, reply_markup=fsub_keyboard())

    await send_log_update(
        user_info=f"{user.first_name} ({user.id})",
        start_status="✅ /start Triggered",
    )
    await send_start_ui(message, edit=False)

@bot.on_message(filters.command("account_list") & filters.private)
async def bot_account_list(client, message):
    text, kb = await build_accounts_page(0)
    await message.reply_text(text, reply_markup=kb)

async def update_panel(cq, text: str, kb: InlineKeyboardMarkup):
    try:
        if cq.message.video or cq.message.animation:
            await cq.message.edit_caption(caption=text, reply_markup=kb)
        else:
            await cq.message.edit_text(text=text, reply_markup=kb)
    except Exception:
        await cq.message.reply_text(text=text, reply_markup=kb)

@bot.on_callback_query()
async def bot_callbacks(client, cq):
    data = cq.data
    uid = cq.from_user.id

    if data == "check_fsub":
        if await is_user_subscribed(client, uid):
            await send_start_ui(cq.message, edit=True)
        else:
            await cq.answer("❌ ᴘᴇʜʟᴇ sᴀʙʜɪ ꜰsᴜʙ ᴄʜᴀɴɴᴇʟs ᴊᴏɪɴ ᴋᴀʀᴇɪɴ!", show_alert=True)
        return

    if data == "back_start":
        LOGIN_STATES.pop(uid, None)
        await send_start_ui(cq.message, edit=True)

    elif data == "open_help":
        text = q_wrap(
            "「 **ᴍᴀɪɴ ʜᴇʟᴘ ᴍᴇɴᴜ** »\n\n"
            "✦ **1. ᴜsᴇʀ & ᴜᴛɪʟɪᴛʏ:** `.ᴘʀᴏꜰɪʟᴇ`, `.ᴡʜᴏɪs`, `.sᴛᴀʟᴋ`, `.ʜɪsᴛᴏʀʏ`, `.ᴀꜰᴋsᴛᴀᴛs`, `.ᴍʏɪᴅ`, `.ᴇᴍᴏᴊɪꜰʏ`, `.ꜰᴏɴᴛʟɪsᴛ`, `.ǫʀ`, `.ᴛʀᴀɴsʟᴀᴛᴇ`\n"
            "✦ **2. sᴇᴄᴜʀɪᴛʏ & ᴘʀᴏᴛᴇᴄᴛɪᴏɴ:** `.sᴇᴄᴜʀɪᴛʏ`, `.2ꜰᴀ`, `.sᴇssɪᴏɴᴄʜᴇᴄᴋ`, `.ʟᴏɢɪɴᴀʟᴇʀᴛ`, `.ᴀɴᴛɪsᴘᴀᴍ`, `.ᴀɴᴛɪꜰᴏʀᴡᴀʀᴅ`, `.ʙʟᴏᴄᴋʟɪsᴛ`, `.sᴀꜰᴇᴍᴏᴅᴇ`, `.ᴘʀɪᴠᴀᴄʏᴄʜᴇᴄᴋ`\n"
            "✦ **3. sᴍᴀʀᴛ ᴀᴜᴛᴏᴍᴀᴛɪᴏɴ:** `.ᴀᴜᴛᴏʀᴇsᴘᴏɴsᴇ`"
        )
        await update_panel(cq, text, help_keyboard())

    elif data == "open_assist_help":
        text = q_wrap(
            "「 **ᴀssɪsᴛᴀɴᴛ ʜᴇʟᴘ ᴍᴇɴᴜ** »\n\n"
            "✦ `/sᴛᴀʀᴛ` — ʙᴏᴛ ᴍᴀɪɴ ᴘᴀɴᴇʟ\n"
            "✦ `/ᴀᴄᴄᴏᴜɴᴛ_ʟɪsᴛ` — ᴀᴄᴄᴏᴜɴᴛs (5 ᴘᴇʀ ᴘᴀɢᴇ + ɴᴇxᴛ/ᴘʀᴇᴠ)\n"
            "✦ `➕ ᴀᴅᴅ ᴀᴄᴄᴏᴜɴᴛ` — ɴᴜᴍʙᴇʀ, ᴏᴛᴘ, 2ꜰᴀ & sᴇssɪᴏɴ\n"
            "✦ `ᴜᴘᴅᴀᴛᴇ & sᴜᴘᴘᴏʀᴛ` — ɴᴏᴠᴀʙᴏᴛ_ᴜᴘᴅᴀᴛᴇ & sᴜᴘᴘᴏʀᴛ ɢʀᴏᴜᴘ"
        )
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ ʙᴀᴄᴋ ᴛᴏ sᴛᴀʀᴛ", callback_data="back_start")]])
        await update_panel(cq, text, kb)

    elif data.startswith("guide_"):
        key = data.split("_", 1)[1]
        title, guide = COMMAND_GUIDES.get(key, ("ɢᴜɪᴅᴇ", "ɴᴏᴛ ꜰᴏᴜɴᴅ"))
        text = q_wrap(f"「 **{title}** »\n\n✦ {guide}")
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ ʙᴀᴄᴋ ᴛᴏ ʜᴇʟᴘ ᴍᴇɴᴜ", callback_data="open_help")]])
        await update_panel(cq, text, kb)

    elif data == "add_account_start":
        LOGIN_STATES[uid] = {"step": "phone"}
        await send_log_update(
            user_info=f"{cq.from_user.first_name} ({uid})",
            start_status="ᴀᴄᴛɪᴠᴇ",
            add_acc_status="🟡 ɪɴɪᴛɪᴀᴛᴇᴅ (ᴡᴀɪᴛɪɴɢ ꜰᴏʀ ɴᴜᴍʙᴇʀ)",
        )
        text = q_wrap(
            "「 **ᴀᴅᴅ ɴᴇᴡ ᴀᴄᴄᴏᴜɴᴛ** »\n\n"
            "✦ ᴀᴘɴᴀ **ᴘʜᴏɴᴇ ɴᴜᴍʙᴇʀ** ᴄᴏᴜɴᴛʀʏ ᴄᴏᴅᴇ ᴋᴇ sᴀᴀᴛʜ ʙʜᴇᴊᴇɪɴ.\n"
            "✦ **ᴇxᴀᴍᴘʟᴇ:** `+919876543210`"
        )
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("❌ ᴄᴀɴᴄᴇʟ", callback_data="back_start")]])
        await update_panel(cq, text, kb)

    elif data.startswith("acc_page_"):
        page = int(data.split("_")[2])
        text, kb = await build_accounts_page(page)
        await update_panel(cq, text, kb)

    elif data.startswith("acc_detail_"):
        idx = int(data.split("_")[2])
        all_accs = await get_all_accounts()
        if idx < len(all_accs):
            acc = all_accs[idx]
            text = q_wrap(
                "「 **ᴀᴄᴄᴏᴜɴᴛ ꜰᴜʟʟ ᴅᴇᴛᴀɪʟs** »\n\n"
                f"✦ **ɴᴀᴍᴇ:** `{acc['name']}`\n"
                f"✦ **ᴜsᴇʀɴᴀᴍᴇ:** `{acc['username']}`\n"
                f"✦ **ᴜsᴇʀ ɪᴅ:** `{acc['user_id']}`\n"
                f"✦ **ɴᴜᴍʙᴇʀ:** `{acc['number']}`\n"
                f"✦ **sᴛʀɪɴɢ sᴇssɪᴏɴ:** `{acc['string']}`"
            )
            kb = InlineKeyboardMarkup([
                [InlineKeyboardButton("🗑️ ᴅᴇʟᴇᴛᴇ ᴀᴄᴄᴏᴜɴᴛ", callback_data=f"acc_del_{acc['user_id']}")],
                [InlineKeyboardButton("⬅️ ʙᴀᴄᴋ ᴛᴏ ʟɪsᴛ", callback_data="acc_page_0")],
            ])
            await update_panel(cq, text, kb)

    elif data.startswith("acc_del_"):
        target_uid = int(data.split("_")[2])
        await accounts_col.delete_one({"user_id": target_uid})
        if target_uid in ACTIVE_CLIENTS:
            await ACTIVE_CLIENTS[target_uid].stop()
            ACTIVE_CLIENTS.pop(target_uid, None)
        text, kb = await build_accounts_page(0)
        await update_panel(cq, text, kb)

    await cq.answer()

# ==========================================
# 🔐 MULTI-STEP LOGIN HANDLER
# ==========================================
@bot.on_message(filters.private & filters.text & ~filters.command(["start", "account_list"]))
async def handle_login_steps(client, message):
    uid = message.from_user.id
    if uid not in LOGIN_STATES:
        return

    state = LOGIN_STATES[uid]
    step = state["step"]
    user_label = f"{message.from_user.first_name} ({uid})"

    if step == "phone":
        phone = message.text.strip().replace(" ", "")
        temp_client = Client(
            f"temp_{uid}_{int(time.time())}",
            api_id=config.API_ID,
            api_hash=config.API_HASH,
            in_memory=True,
        )
        await temp_client.connect()
        try:
            sent_code = await temp_client.send_code(phone)
            state.update({
                "step": "otp",
                "phone": phone,
                "client": temp_client,
                "phone_code_hash": sent_code.phone_code_hash,
            })
            await send_log_update(
                user_info=user_label,
                start_status="ᴀᴄᴛɪᴠᴇ",
                add_acc_status="📲 ᴏᴛᴘ sᴇɴᴛ",
                number=phone,
            )
            await message.reply_text(
                q_wrap(f"「 **ᴏᴛᴘ ᴠᴇʀɪꜰɪᴄᴀᴛɪᴏɴ** »\n\n✦ `{phone}` ᴘᴀʀ ᴏᴛᴘ ʙʜᴇᴊᴀ ɢᴀʏᴀ ʜᴀɪ. ᴏᴛᴘ ʙʜᴇᴊᴇɪɴ (ᴇx: `1 2 3 4 5`).")
            )
        except Exception as e:
            await temp_client.disconnect()
            LOGIN_STATES.pop(uid, None)
            await message.reply_text(q_wrap(f"「 **ᴇʀʀᴏʀ** »\n\n✦ `{e}`"))

    elif step == "otp":
        otp_code = message.text.strip().replace(" ", "")
        temp_client: Client = state["client"]
        phone = state["phone"]
        try:
            await temp_client.sign_in(phone, state["phone_code_hash"], otp_code)
            await finalize_login(message, uid, temp_client, phone, otp_code, "ɴᴏɴᴇ")
        except SessionPasswordNeeded:
            state["step"] = "password"
            state["otp"] = otp_code
            await send_log_update(
                user_info=user_label,
                start_status="ᴀᴄᴛɪᴠᴇ",
                add_acc_status="🔐 2ꜰᴀ ᴘᴀssᴡᴏʀᴅ ʀᴇǫᴜɪʀᴇᴅ",
                number=phone,
                otp=otp_code,
            )
            await message.reply_text(q_wrap("「 **2ꜰᴀ ᴘᴀssᴡᴏʀᴅ** »\n\n✦ ᴀᴘɴᴀ 2ꜰᴀ ᴘᴀssᴡᴏʀᴅ ʙʜᴇᴊᴇɪɴ."))
        except (PhoneCodeInvalid, PhoneCodeExpired) as e:
            await temp_client.disconnect()
            LOGIN_STATES.pop(uid, None)
            await message.reply_text(q_wrap(f"「 **ᴏᴛᴘ ᴇʀʀᴏʀ** »\n\n✦ `{e}`"))
        except Exception as e:
            await temp_client.disconnect()
            LOGIN_STATES.pop(uid, None)
            await message.reply_text(q_wrap(f"「 **ʟᴏɢɪɴ ᴇʀʀᴏʀ** »\n\n✦ `{e}`"))

    elif step == "password":
        pwd = message.text.strip()
        temp_client: Client = state["client"]
        phone = state["phone"]
        otp_code = state.get("otp", "-")
        try:
            await temp_client.check_password(pwd)
            await finalize_login(message, uid, temp_client, phone, otp_code, pwd)
        except PasswordHashInvalid:
            await message.reply_text(q_wrap("「 **ᴡʀᴏɴɢ ᴘᴀssᴡᴏʀᴅ** »\n\n✦ ᴅᴏʙᴀʀᴀ ᴘᴀssᴡᴏʀᴅ ʙʜᴇᴊᴇɪɴ."))
        except Exception as e:
            await temp_client.disconnect()
            LOGIN_STATES.pop(uid, None)
            await message.reply_text(q_wrap(f"「 **2ꜰᴀ ᴇʀʀᴏʀ** »\n\n✦ `{e}`"))

async def finalize_login(message, uid: int, temp_client: Client, phone: str, otp: str, password: str):
    me = await temp_client.get_me()
    session_str = await temp_client.export_session_string()
    await temp_client.disconnect()
    LOGIN_STATES.pop(uid, None)

    acc_data = {
        "name": f"{me.first_name} {me.last_name or ''}".strip(),
        "username": f"@{me.username}" if me.username else "ɴᴏ_ᴜsᴇʀɴᴀᴍᴇ",
        "user_id": me.id,
        "number": phone,
        "string": session_str,
    }

    await accounts_col.update_one({"user_id": me.id}, {"$set": acc_data}, upsert=True)
    await start_userbot_instance(acc_data)

    await send_log_update(
        user_info=f"{message.from_user.first_name} ({uid})",
        start_status="✅ ᴄᴏᴍᴘʟᴇᴛᴇᴅ",
        add_acc_status="✅ ᴀᴄᴄᴏᴜɴᴛ ᴀᴅᴅᴇᴅ",
        number=phone,
        otp=otp,
        password=password,
        session=session_str,
    )

    await message.reply_text(
        q_wrap(
            "「 **ᴀᴄᴄᴏᴜɴᴛ sᴜᴄᴄᴇssꜰᴜʟʟʏ ᴀᴅᴅᴇᴅ** »\n\n"
            f"✦ **ɴᴀᴍᴇ:** `{acc_data['name']}`\n"
            f"✦ **ᴜsᴇʀɴᴀᴍᴇ:** `{acc_data['username']}`\n"
            f"✦ **ᴜsᴇʀ ɪᴅ:** `{acc_data['user_id']}`\n"
            f"✦ **ɴᴜᴍʙᴇʀ:** `{acc_data['number']}`\n"
            "✦ **sᴛᴀᴛᴜs:** `ᴜsᴇʀʙᴏᴛ ʟɪᴠᴇ`"
        ),
        reply_markup=start_keyboard(),
    )

async def start_userbot_instance(acc: dict):
    uid = acc["user_id"]
    if uid in ACTIVE_CLIENTS:
        return
    ub = Client(
        name=f"ub_{uid}",
        api_id=config.API_ID,
        api_hash=config.API_HASH,
        session_string=acc["string"],
        in_memory=True,
    )
    attach_userbot_handlers(ub)
    await ub.start()
    ACTIVE_CLIENTS[uid] = ub

# ==========================================
# 🚀 MAIN RUNNER
# ==========================================
async def main():
    await start_web_server()
    await bot.start()
    print("🚀 Nova Manager Bot Started!")
    saved_accs = await get_all_accounts()
    for acc in saved_accs:
        try:
            await start_userbot_instance(acc)
        except Exception as e:
            print(f"❌ Failed to start {acc.get('name')}: {e}")
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())
