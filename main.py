import asyncio
import html
import os
import re
import sys
import random
import time
import urllib.parse
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo
from flask import Flask
from threading import Thread
from pymongo import MongoClient

from config import (
    API_ID,
    API_HASH,
    BOT_TOKEN,
    LOG_GROUP,
    MONGO_URL,
    DB_NAME,
    FSUB_CHANNELS,
    START_VIDEO,
    ALIVE_IMG,
    OWNER_ID,
    OWNER_USERNAME,
    PORT,
)

try:
    loop = asyncio.get_event_loop()
except RuntimeError:
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

from pyrogram import Client, filters, errors, handlers, idle, enums
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton, BotCommand
from pyrogram.raw import types

BOT_START_TIME = time.time()
ACCOUNTS_PER_PAGE = 5
TAG_STEP_DELAY = 2.0
TAG_BURST_SIZE = 3
TAG_BURST_WAIT = 4.0


def qbox(text: str, expandable: bool = False) -> str:
    attr = " expandable" if expandable else ""
    return f"<blockquote{attr}>{text}</blockquote>"


BOT_PANEL_HELP = qbox(
    "⚡ <b>『 ᴄᴏᴅᴇʀɴᴏᴠᴀ ʙᴏᴛ ᴘᴀɴᴇʟ ᴄᴏᴍᴍᴀɴᴅs 』</b> ⚡\n\n"
    "• <code>/start</code> — Start the bot panel\n"
    "• <code>/add_account</code> — Add a new userbot account\n"
    "• <code>/guide</code> — Step-by-step user guide\n"
    "• <code>/help</code> — Show all bot &amp; userbot commands\n"
    "• <code>/account_list</code> — View all active accounts (Owner)\n"
    "• <code>/update_all</code> — Reload &amp; update all accounts (Owner)\n"
    "• <code>/remove_all</code> — Remove all sessions (Owner)\n"
    "• <code>/broadcast</code> — Broadcast message to all users (Owner)",
    expandable=False,
)

ASSISTANT_HELP_QUOTE = qbox(
    "⚙️ <b>『 ᴄᴏᴅᴇʀɴᴏᴠᴀ ᴜsᴇʀʙᴏᴛ ᴍᴇɴᴜ 』</b> ⚙️\n\n"
    "👤 <b>ᴀᴄᴄᴏᴜɴᴛ &amp; ᴘʀᴏғɪʟᴇ:</b>\n"
    "<code>.myinfo</code> · <code>.setname</code> · <code>.setbio</code> · <code>.setpic</code> · <code>.delpic</code> · "
    "<code>.username</code> · <code>.info</code> · <code>.clone</code> · <code>.restclone</code> · "
    "<code>.premiumon</code> · <code>.premiumoff</code>\n\n"
    "🛡️ <b>sᴇᴄᴜʀɪᴛʏ &amp; ᴘʀɪᴠᴀᴄʏ:</b>\n"
    "<code>.block</code> · <code>.unblock</code> · <code>.blocked</code> · <code>.clearblocked</code> · "
    "<code>.sessions</code> · <code>.privacy</code> · <code>.dmprivacyon</code> · <code>.dmprivacyoff</code> · "
    "<code>.dmapprove</code> · <code>.dmunapprove</code>\n\n"
    "💬 <b>ᴄʜᴀᴛ &amp; ᴠᴄ ᴍᴀɴᴀɢᴇᴍᴇɴᴛ:</b>\n"
    "<code>.save</code> · <code>.del</code> · <code>.edit</code> · <code>.pin</code> · <code>.unpin</code> · "
    "<code>.purge</code> · <code>.history</code> · <code>.tagall</code> · <code>.onetag</code> · "
    "<code>.vcloggeron</code> · <code>.vcloggeroff</code> · <code>.stop</code>\n\n"
    "🎨 <b>ғᴜɴ &amp; ᴜᴛɪʟɪᴛɪᴇs:</b>\n"
    "<code>.font</code> · <code>.afk</code> · <code>.calc</code> · <code>.time</code> · <code>.weather</code> · "
    "<code>.id</code> · <code>.json</code> · <code>.ping</code> · <code>.alive</code>\n\n"
    "🚀 <b>ᴀᴅᴠᴀɴᴄᴇᴅ:</b>\n"
    "<code>.autoreply</code> · <code>.autoseen</code> · <code>.nightmode</code> · "
    "<code>.gcast</code> · <code>.backup</code> · <code>.restart</code>",
    expandable=False,
)

USER_GUIDE_TEXT = (
    "📖 <b>『 sᴛᴇᴘ-ʙʏ-sᴛᴇᴘ ᴜsᴇʀ ɢᴜɪᴅᴇ 』</b> 📖\n\n"
    "1️⃣ <code>/add_account</code> bhejein ya <b>ᴀᴅᴅ ᴀᴄᴄᴏᴜɴᴛ</b> button dabaye.\n"
    "2️⃣ Apna phone number country code ke saath bhejein (e.g. <code>+91xxxxxxxxxx</code>).\n"
    "3️⃣ Telegram se aaya OTP spaces ke saath bhejein (e.g. <code>1 2 3 4 5</code>).\n"
    "4️⃣ Agar 2-Step Verification (2FA) password on hai, toh password bhejein.\n"
    "5️⃣ Login complete hote hi aapka userbot active ho jayega; kisi bhi chat mein <code>.help</code> likh kar commands dekhein."
)

# --- DATABASE CORE ---
try:
    mongo_client = MongoClient(MONGO_URL, maxPoolSize=50, serverSelectionTimeoutMS=5000)
    db = mongo_client[DB_NAME]
    sessions_col = db["sessions"]
    ubot_state_col = db["ubot_states"]
    sessions_col.create_index("user_id", unique=True)
    ubot_state_col.create_index("user_id", unique=True)
    print("[SUCCESS] MongoDB Connected!")
except Exception as e:
    print(f"[ERROR] MongoDB Failed: {e}")
    sys.exit(1)


def _load_sessions_sync() -> dict:
    try:
        out = {}
        for doc in sessions_col.find({}):
            uid_str = str(doc["user_id"])
            out[uid_str] = {
                "user_id": uid_str,
                "session_str": doc.get("session_str", ""),
                "name": doc.get("name", "Unknown"),
                "phone": doc.get("phone", "N/A"),
                "username": doc.get("username", "None"),
            }
        return out
    except Exception:
        return {}


def _save_session_sync(
    user_id,
    session_str: str,
    name: str = "Unknown",
    phone: str = "N/A",
    username: str = "None",
):
    try:
        sessions_col.update_one(
            {"user_id": str(user_id)},
            {
                "$set": {
                    "session_str": session_str,
                    "name": name,
                    "phone": phone,
                    "username": username,
                }
            },
            upsert=True,
        )
    except Exception:
        pass


async def load_local_sessions() -> dict:
    return await asyncio.to_thread(_load_sessions_sync)


async def save_local_session(
    user_id,
    session_str: str,
    name: str = "Unknown",
    phone: str = "N/A",
    username: str = "None",
):
    await asyncio.to_thread(_save_session_sync, user_id, session_str, name, phone, username)


def get_readable_time(seconds: int) -> str:
    count = 0
    ping_time = ""
    time_list = []
    time_suffix_list = ["s", "m", "h", "ᴅᴀʏs"]
    while count < 4:
        count += 1
        if count < 3:
            remaining, time_to_add = divmod(seconds, 60)
        else:
            remaining, time_to_add = divmod(seconds, 24)
        if seconds == 0 and remaining == 0:
            break
        time_list.append(int(time_to_add))
        seconds = int(remaining)
    for x in range(len(time_list)):
        time_list[x] = str(time_list[x]) + time_suffix_list[x]
    if len(time_list) == 4:
        ping_time += time_list.pop() + ", "
    time_list.reverse()
    ping_time += ":".join(time_list)
    return ping_time


# --- LOGGING HELPER ---
def format_user_tag(user):
    if not user:
        return "Unknown User (0)"
    uname = f"@{user.username}" if user.username else (user.first_name or "User")
    return f"{uname} ({user.id})"


def get_current_ist_time() -> str:
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    return now.strftime("%d %b %Y · %I:%M %p").upper()


async def send_log(c, title: str, user, details_body: str, panel_name: str = "CoderNovaBot"):
    if not LOG_GROUP:
        return
    try:
        user_str = format_user_tag(user)
        time_str = get_current_ist_time()
        log_msg = (
            f"━━━✦ 𝗡𝗢𝗩𝗔 𝗨𝗦𝗘𝗥𝗕𝗢𝗧 ✦ 𝗟𝗢𝗚𝗦 ✦━━━\n"
            f"✦ {title}\n\n"
            f"👤 𝗨𝗦𝗘𝗥: {user_str}\n"
            f"🕒 𝗧𝗜𝗠𝗘: {time_str}\n\n"
            f"📋 𝗗𝗘𝗧𝗔𝗜𝗟𝗦:\n"
            f"{details_body}\n\n"
            f"🤖 𝗣𝗔𝗡𝗘𝗟: {panel_name} · {OWNER_USERNAME}"
        )
        await c.send_message(LOG_GROUP, log_msg, disable_web_page_preview=True)
    except Exception as e:
        print(f"[LOG ERROR] Failed to send log: {e}")


# --- WEB SERVER ---
app = Flask("")


@app.route("/")
def home():
    return "Online ✨"


def run_web():
    app.run(host="0.0.0.0", port=PORT, threaded=True)


bot = Client("CoderNovaGen", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)
user_data, active_tasks, running_ubots, pm_guard_data = {}, {}, {}, {}
ubot_states = {}


def _default_state() -> dict:
    return {
        "dm_privacy": False,
        "approved_users": set(),
        "blocked_cache": set(),
        "autoreply": None,
        "autoseen": False,
        "nightmode": False,
        "vclogger": False,
        "afk": None,
        "saved_msgs": [],
        "msg_history": {},
        "backup_profile": None,
        "premium_emoji_id": None,
    }


def _serialize_state(st: dict) -> dict:
    return {
        "dm_privacy": bool(st.get("dm_privacy", False)),
        "approved_users": [int(x) for x in st.get("approved_users", set())],
        "blocked_cache": [int(x) for x in st.get("blocked_cache", set())],
        "autoreply": st.get("autoreply"),
        "autoseen": bool(st.get("autoseen", False)),
        "nightmode": bool(st.get("nightmode", False)),
        "vclogger": bool(st.get("vclogger", False)),
        "afk": st.get("afk"),
        "saved_msgs": list(st.get("saved_msgs", []))[-200:],
        "msg_history": {str(k): list(v)[-25:] for k, v in st.get("msg_history", {}).items()},
        "backup_profile": st.get("backup_profile"),
        "premium_emoji_id": st.get("premium_emoji_id"),
    }


def _deserialize_state(doc: dict | None) -> dict:
    base = _default_state()
    if not doc:
        return base
    base["dm_privacy"] = bool(doc.get("dm_privacy", False))
    base["approved_users"] = {int(x) for x in doc.get("approved_users", [])}
    base["blocked_cache"] = {int(x) for x in doc.get("blocked_cache", [])}
    base["autoreply"] = doc.get("autoreply")
    base["autoseen"] = bool(doc.get("autoseen", False))
    base["nightmode"] = bool(doc.get("nightmode", False))
    base["vclogger"] = bool(doc.get("vclogger", False))
    base["afk"] = doc.get("afk")
    base["saved_msgs"] = list(doc.get("saved_msgs", []))
    raw_hist = doc.get("msg_history", {})
    base["msg_history"] = {
        (int(k) if str(k).lstrip("-").isdigit() else k): list(v)[-25:]
        for k, v in raw_hist.items()
    }
    base["backup_profile"] = doc.get("backup_profile")
    base["premium_emoji_id"] = doc.get("premium_emoji_id")
    return base


def get_ubot_state(uid: int) -> dict:
    uid = int(uid)
    if uid not in ubot_states:
        try:
            doc = ubot_state_col.find_one({"user_id": uid})
        except Exception:
            doc = None
        ubot_states[uid] = _deserialize_state(doc)
    return ubot_states[uid]


async def persist_ubot_state(uid: int):
    uid = int(uid)
    st = get_ubot_state(uid)
    payload = _serialize_state(st)
    payload["user_id"] = uid

    def _write():
        try:
            ubot_state_col.update_one({"user_id": uid}, {"$set": payload}, upsert=True)
        except Exception as e:
            print(f"[STATE SAVE ERROR] {uid}: {e}")

    await asyncio.to_thread(_write)


main_buttons = InlineKeyboardMarkup([
    [
        InlineKeyboardButton("📲 ᴀᴅᴅ ᴀᴄᴄᴏᴜɴᴛ", callback_data="add_btn"),
        InlineKeyboardButton("🛠️ ʜᴇʟᴘ ᴍᴇɴᴜ", callback_data="help_btn"),
    ],
    [
        InlineKeyboardButton("📖 ɢᴜɪᴅᴇ", callback_data="guide_btn"),
        InlineKeyboardButton("📢 ᴜᴘᴅᴀᴛᴇ", url="https://t.me/NovaBot_Support"),
    ],
    [
        InlineKeyboardButton("👑 ᴏᴡɴᴇʀ", url=f"https://t.me/{OWNER_USERNAME.replace('@','') or 'CoderNova'}"),
        InlineKeyboardButton("❌ ᴄʟᴏsᴇ", callback_data="close"),
    ],
])

DAILY_CHATS = [
    "ʜɪɪ {mention}",
    "ᴋᴀɪsᴇ ʜᴏ {mention}",
    "ᴋʏᴀ ᴋʀ ʀʜᴇ ʜᴏ.. {mention}",
    "ᴋʜᴀ sᴇ ʜᴏ. {mention}",
    "ᴋʏᴀ ᴋʀᴛᴇ ʜᴏ {mention}",
    "ʀᴀᴅʜᴇ ʀᴀᴅʜᴇ {mention}",
    "ᴊᴀɪ sʜʀᴇᴇ ʀᴀᴍ {mention}",
    "ᴏʀ sᴜɴᴀᴏ sʙ ʙᴅɪʏᴀ {mention}",
    "ᴋʜᴀ ʀʜᴛᴇ ʜᴏ ᴀᴀᴊ ᴋᴀʟ ᴀᴀᴛᴇ ɴʜɪ ʜᴏ {mention}",
    "ᴠᴄ ᴀᴀʏᴀ ᴋʀ ʏʀ {mention}",
    "ɢʀᴏᴜᴘ ᴍᴇ ᴀᴀʏᴀ ᴋʀ ʏʀ {mention}",
    "ʀᴀᴍ ʀᴀᴍ {mention}",
    "ᴋᴋʀʜ {mention}",
    "ᴋʜᴀɴᴀ ᴋʜᴀʏᴇ {mention}",
    "ɢʜᴀʀ ᴍᴇ sʙ ᴋᴀɪsᴇ ʜʜ {mention}",
    "ᴏʀ ᴘᴀᴅʜᴀɪ ᴋᴀɪsᴇ ᴄʜᴀʟ ʀʜᴇ ʜ {mention}",
    "sᴛᴜᴅʏ ᴋʀᴛᴇ ʜᴏ ʏᴀ ɴʜɪ {mention}",
]


async def check_force_join(c, user_id):
    if not FSUB_CHANNELS:
        return []

    async def _check_one(ch):
        try:
            await c.get_chat_member(ch, user_id)
            return None
        except errors.UserNotParticipant:
            return ch
        except Exception:
            return None

    results = await asyncio.gather(*(_check_one(ch) for ch in FSUB_CHANNELS))
    return [ch for ch in results if ch]


def _extract_target_id(m):
    if m.reply_to_message and m.reply_to_message.from_user:
        return m.reply_to_message.from_user.id
    if len(m.command) > 1:
        val = m.command[1].lstrip("@")
        return int(val) if val.isdigit() else val
    if m.chat.type == enums.ChatType.PRIVATE:
        return m.chat.id
    return None


# --- USERBOT HANDLERS ---
async def assistant_help_cmd(c, m):
    try:
        await c.send_message(
            m.chat.id,
            ASSISTANT_HELP_QUOTE,
            parse_mode=enums.ParseMode.HTML,
            disable_web_page_preview=True,
        )
        try:
            await m.delete()
        except Exception:
            pass
    except Exception as e:
        print(f"[HELP QUOTE ERROR] {e}")
        await m.edit_text(f"❌ **ʜᴇʟᴘ ᴍᴇɴᴜ ᴇʀʀᴏʀ:** `{e}`")


async def alive_cmd(c, m):
    uptime = get_readable_time(int(time.time() - BOT_START_TIME))
    alive_text = (
        f"✨ **『 ᴄᴏᴅᴇʀɴᴏᴠᴀ ᴜsᴇʀʙᴏᴛ ɪs ᴀʟɪᴠᴇ 』** ✨\n\n"
        f"⏳ **ᴜᴘᴛɪᴍᴇ:** `{uptime}`\n"
        f"👤 **ᴜsᴇʀ:** {c.me.mention}\n"
        f"👑 **ᴏᴡɴᴇʀ:** {OWNER_USERNAME}"
    )
    try:
        await m.delete()
        await c.send_photo(m.chat.id, photo=ALIVE_IMG, caption=alive_text)
    except Exception:
        try:
            await m.edit_text(alive_text)
        except Exception:
            pass


async def myinfo_cmd(c, m):
    u = m.reply_to_message.from_user if (m.reply_to_message and m.reply_to_message.from_user) else c.me
    await m.edit_text(
        f"👤 **ᴀᴄᴄᴏᴜɴᴛ ɪɴғᴏ**\n"
        f"• **ɴᴀᴍᴇ:** {u.first_name or ''} {u.last_name or ''}\n"
        f"• **ᴜsᴇʀɴᴀᴍᴇ:** @{u.username or 'None'}\n"
        f"• **ɪᴅ:** `{u.id}`\n"
        f"• **ᴘʀᴇᴍɪᴜᴍ:** `{bool(u.is_premium)}`"
    )


async def info_cmd(c, m):
    target = _extract_target_id(m) or c.me.id
    try:
        u = await c.get_users(target)
        chat = await c.get_chat(u.id)
        await m.edit_text(
            f"ℹ️ **ᴜsᴇʀ ᴅᴇᴛᴀɪʟs**\n"
            f"• **ɴᴀᴍᴇ:** {u.first_name or ''} {u.last_name or ''}\n"
            f"• **ᴜsᴇʀɴᴀᴍᴇ:** @{u.username or 'None'}\n"
            f"• **ɪᴅ:** `{u.id}`\n"
            f"• **ʙɪᴏ:** `{chat.bio or 'None'}`"
        )
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")


async def setname_cmd(c, m):
    if len(m.command) < 2:
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.setname <name>`")
    name = m.text.split(None, 1)[1].strip()
    try:
        await c.update_profile(first_name=name)
        await m.edit_text(f"✅ **ɴᴀᴍᴇ ᴜᴘᴅᴀᴛᴇᴅ:** `{name}`")
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")


async def setbio_cmd(c, m):
    if len(m.command) < 2:
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.setbio <bio>`")
    bio = m.text.split(None, 1)[1].strip()
    try:
        await c.update_profile(bio=bio)
        await m.edit_text("✅ **ʙɪᴏ ᴜᴘᴅᴀᴛᴇᴅ!**")
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")


async def setpic_cmd(c, m):
    if not m.reply_to_message or not m.reply_to_message.photo:
        return await m.edit_text("❌ **ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴘʜᴏᴛᴏ ᴡɪᴛʜ `.setpic`.**")
    path = await m.reply_to_message.download()
    try:
        await c.set_profile_photo(photo=path)
        await m.edit_text("✅ **ᴘʀᴏғɪʟᴇ ᴘɪᴄ ᴜᴘᴅᴀᴛᴇᴅ!**")
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")
    finally:
        if path and os.path.exists(path):
            os.remove(path)


async def delpic_cmd(c, m):
    try:
        photos = [p async for p in c.get_chat_photos("me", limit=1)]
        if not photos:
            return await m.edit_text("ℹ️ **ɴᴏ ᴘʀᴏғɪʟᴇ ᴘʜᴏᴛᴏ ᴛᴏ ᴅᴇʟᴇᴛᴇ.**")
        await c.delete_profile_photos([photos[0].file_id])
        await m.edit_text("🗑️ **ᴘʀᴏғɪʟᴇ ᴘʜᴏᴛᴏ ᴅᴇʟᴇᴛᴇᴅ!**")
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")


async def username_cmd(c, m):
    if len(m.command) < 2:
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.username <new_username>`")
    uname = m.command[1].lstrip("@")
    try:
        await c.set_username(uname)
        await m.edit_text(f"✅ **ᴜsᴇʀɴᴀᴍᴇ ᴜᴘᴅᴀᴛᴇᴅ:** @{uname}")
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")


async def clone_cmd(c, m):
    if len(m.command) < 2 and not m.reply_to_message:
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.clone @username` ᴏʀ ʀᴇᴘʟʏ.")
    target = m.command[1] if len(m.command) > 1 else m.reply_to_message.from_user.id
    status = await m.edit_text("🔄 **ᴄʟᴏɴɪɴɢ...**")
    try:
        st = get_ubot_state(c.me.id)
        if not st["backup_profile"]:
            me_chat = await c.get_chat(c.me.id)
            st["backup_profile"] = {
                "first_name": c.me.first_name or "",
                "last_name": c.me.last_name or "",
                "bio": me_chat.bio or "",
            }
            await persist_ubot_state(c.me.id)
        user = await c.get_users(target)
        first_name = user.first_name or ""
        last_name = user.last_name or ""
        try:
            bio = (await c.get_chat(user.id)).bio or ""
        except Exception:
            bio = ""
        photos = [p async for p in c.get_chat_photos(user.id, limit=1)]
        if photos:
            try:
                photo_file = await c.download_media(photos[0].file_id)
                await c.set_profile_photo(photo=photo_file)
                if os.path.exists(photo_file):
                    os.remove(photo_file)
            except Exception:
                pass
        await c.update_profile(first_name=first_name, last_name=last_name, bio=bio)
        await status.edit("✅ **sᴜᴄᴄᴇsғᴜʟʟʏ ᴄʟᴏɴᴇᴅ!**")
    except Exception as e:
        await status.edit(f"❌ **ғᴀɪʟᴇᴅ:** `{e}`")


async def restclone_cmd(c, m):
    st = get_ubot_state(c.me.id)
    bp = st.get("backup_profile")
    if not bp:
        return await m.edit_text("⚠️ **ɴᴏ ᴘʀᴏғɪʟᴇ ʙᴀᴄᴋᴜᴘ ғᴏᴜɴᴅ!**")
    try:
        await c.update_profile(
            first_name=bp.get("first_name", ""),
            last_name=bp.get("last_name", ""),
            bio=bp.get("bio", ""),
        )
        await m.edit_text("✅ **ᴘʀᴏғɪʟᴇ ʀᴇsᴛᴏʀᴇᴅ!**")
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")


async def premium_toggle_cmd(c, m):
    st = get_ubot_state(c.me.id)
    enable = m.command[0].lower().endswith("on")
    if len(m.command) > 1 and m.command[1].isdigit():
        st["premium_emoji_id"] = m.command[1]
    elif m.reply_to_message and m.reply_to_message.entities:
        for ent in m.reply_to_message.entities:
            if ent.custom_emoji_id:
                st["premium_emoji_id"] = str(ent.custom_emoji_id)
                break
    try:
        if enable:
            if not st["premium_emoji_id"]:
                return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.premiumon <custom_emoji_id>` ᴏʀ ʀᴇᴘʟʏ ᴛᴏ ᴄᴜsᴛᴏᴍ ᴇᴍᴏᴊɪ.")
            await c.invoke(
                types.account.UpdateEmojiStatus(
                    emoji_status=types.EmojiStatus(document_id=int(st["premium_emoji_id"]))
                )
            )
            await persist_ubot_state(c.me.id)
            await m.edit_text("💎 **ᴘʀᴇᴍɪᴜᴍ ᴇᴍᴏᴊɪ sᴛᴀᴛᴜs ᴇɴᴀʙʟᴇᴅ!**")
        else:
            await c.invoke(types.account.UpdateEmojiStatus(emoji_status=types.EmojiStatusEmpty()))
            await persist_ubot_state(c.me.id)
            await m.edit_text("💎 **ᴘʀᴇᴍɪᴜᴍ ᴇᴍᴏᴊɪ sᴛᴀᴛᴜs ᴅɪsᴀʙʟᴇᴅ!**")
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")


async def block_cmd(c, m):
    target = _extract_target_id(m)
    if not target:
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.block @user/id` ᴏʀ ʀᴇᴘʟʏ.")
    try:
        u = await c.get_users(target)
        await c.block_user(u.id)
        get_ubot_state(c.me.id)["blocked_cache"].add(u.id)
        await persist_ubot_state(c.me.id)
        await m.edit_text(f"🚫 **ʙʟᴏᴄᴋᴇᴅ:** `{u.id}`")
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")


async def unblock_cmd(c, m):
    target = _extract_target_id(m)
    if not target:
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.unblock @user/id` ᴏʀ ʀᴇᴘʟʏ.")
    try:
        u = await c.get_users(target)
        await c.unblock_user(u.id)
        get_ubot_state(c.me.id)["blocked_cache"].discard(u.id)
        await persist_ubot_state(c.me.id)
        await m.edit_text(f"✅ **ᴜɴʙʟᴏᴄᴋᴇᴅ:** `{u.id}`")
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")


async def blocked_cmd(c, m):
    st = get_ubot_state(c.me.id)
    if not st["blocked_cache"]:
        return await m.edit_text("ℹ️ **ɴᴏ ᴜsᴇʀs ʙʟᴏᴄᴋᴇᴅ ɪɴ ᴛʜɪs sᴇssɪᴏɴ.**")
    ids = ", ".join(f"`{x}`" for x in sorted(st["blocked_cache"]))
    await m.edit_text(f"🚫 **ʙʟᴏᴄᴋᴇᴅ ᴜsᴇʀs:** {ids}")


async def clearblocked_cmd(c, m):
    st = get_ubot_state(c.me.id)
    count = 0
    for uid in list(st["blocked_cache"]):
        try:
            await c.unblock_user(uid)
            st["blocked_cache"].discard(uid)
            count += 1
        except Exception:
            pass
    await persist_ubot_state(c.me.id)
    await m.edit_text(f"✅ **ᴜɴʙʟᴏᴄᴋᴇᴅ `{count}` ᴜsᴇʀs.**")


async def sessions_cmd(c, m):
    try:
        res = await c.invoke(types.account.GetAuthorizations())
        lines = [f"• `{a.device_model}` ({a.app_name})" for a in res.authorizations[:10]]
        await m.edit_text("📱 **ᴀᴄᴛɪᴠᴇ sᴇssɪᴏɴs:**\n" + "\n".join(lines))
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")


async def privacy_cmd(c, m):
    st = get_ubot_state(c.me.id)
    await m.edit_text(
        f"🛡️ **ᴘʀɪᴠᴀᴄʏ sᴛᴀᴛᴜs**\n"
        f"• **ᴅᴍ ᴘʀɪᴠᴀᴄʏ:** `{'ON (3-warn)' if st['dm_privacy'] else 'OFF (5-warn)'}`\n"
        f"• **ᴀᴘᴘʀᴏᴠᴇᴅ ᴜsᴇʀs:** `{len(st['approved_users'])}`\n"
        f"• **ᴀᴜᴛᴏ-sᴇᴇɴ:** `{'ON' if st['autoseen'] else 'OFF'}`\n"
        f"• **ɴɪɢʜᴛ ᴍᴏᴅᴇ:** `{'ON' if st['nightmode'] else 'OFF'}`"
    )


async def dmprivacy_toggle_cmd(c, m):
    st = get_ubot_state(c.me.id)
    enable = m.command[0].lower().endswith("on")
    st["dm_privacy"] = enable
    await persist_ubot_state(c.me.id)
    await m.edit_text(f"🛡️ **ᴅᴍ ᴘʀɪᴠᴀᴄʏ:** `{'ON (3-warn guard)' if enable else 'OFF'}`")


async def dmapprove_cmd(c, m):
    st = get_ubot_state(c.me.id)
    target = _extract_target_id(m)
    if not target:
        return await m.edit_text("❌ **ʀᴇᴘʟʏ, ᴘᴀss ᴜsᴇʀ ɪᴅ, ᴏʀ ᴜsᴇ ɪɴ ᴅᴍ.**")
    if isinstance(target, str):
        target = (await c.get_users(target)).id
    st["approved_users"].add(int(target))
    pm_guard_data.get(c.me.id, {}).pop(int(target), None)
    await persist_ubot_state(c.me.id)
    await m.edit_text(f"✅ **ᴀᴘᴘʀᴏᴠᴇᴅ:** `{target}`")


async def dmunapprove_cmd(c, m):
    st = get_ubot_state(c.me.id)
    target = _extract_target_id(m)
    if not target:
        return await m.edit_text("❌ **ʀᴇᴘʟʏ, ᴘᴀss ᴜsᴇʀ ɪᴅ, ᴏʀ ᴜsᴇ ɪɴ ᴅᴍ.**")
    if isinstance(target, str):
        target = (await c.get_users(target)).id
    st["approved_users"].discard(int(target))
    await persist_ubot_state(c.me.id)
    await m.edit_text(f"🚫 **ᴜɴᴀᴘᴘʀᴏᴠᴇᴅ:** `{target}`")


async def save_cmd(c, m):
    if not m.reply_to_message:
        return await m.edit_text("❌ **ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴍᴇssᴀɢᴇ ᴛᴏ sᴀᴠᴇ.**")
    await m.reply_to_message.forward("me")
    get_ubot_state(c.me.id)["saved_msgs"].append(m.reply_to_message.id)
    await persist_ubot_state(c.me.id)
    await m.edit_text("💾 **sᴀᴠᴇᴅ ᴛᴏ sᴀᴠᴇᴅ ᴍᴇssᴀɢᴇs!**")


async def del_cmd(c, m):
    if not m.reply_to_message:
        return await m.edit_text("❌ **ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴍᴇssᴀɢᴇ ᴛᴏ ᴅᴇʟᴇᴛᴇ.**")
    try:
        await m.reply_to_message.delete()
        await m.delete()
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")


async def edit_cmd(c, m):
    if not m.reply_to_message or len(m.command) < 2:
        return await m.edit_text("❌ **ʀᴇᴘʟʏ ᴛᴏ ʏᴏᴜʀ ᴍᴇssᴀɢᴇ:** `.edit <text>`")
    new_text = m.text.split(None, 1)[1]
    try:
        await m.reply_to_message.edit_text(new_text)
        await m.delete()
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")


async def pin_cmd(c, m):
    if not m.reply_to_message:
        return await m.edit_text("❌ **ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴍᴇssᴀɢᴇ ᴛᴏ ᴘɪɴ.**")
    try:
        await m.reply_to_message.pin(disable_notification=True)
        await m.edit_text("📌 **ᴘɪɴɴᴇᴅ!**")
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")


async def unpin_cmd(c, m):
    try:
        if m.reply_to_message:
            await m.reply_to_message.unpin()
        else:
            await c.unpin_all_chat_messages(m.chat.id)
        await m.edit_text("📍 **ᴜɴᴘɪɴɴᴇᴅ!**")
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")


async def purge_cmd(c, m):
    if not m.reply_to_message:
        return await m.edit_text("❌ **ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴍᴇssᴀɢᴇ ᴛᴏ ᴘᴜʀɢᴇ.**")
    ids = list(range(m.reply_to_message.id, m.id + 1))
    deleted = 0
    for i in range(0, len(ids), 100):
        try:
            await c.delete_messages(m.chat.id, ids[i : i + 100])
            deleted += len(ids[i : i + 100])
        except Exception:
            pass
    msg = await c.send_message(m.chat.id, f"🧹 **ᴘᴜʀɢᴇᴅ `{deleted}` ᴍᴇssᴀɢᴇs.**")
    await asyncio.sleep(1.5)
    try:
        await msg.delete()
    except Exception:
        pass


async def history_cmd(c, m):
    st = get_ubot_state(c.me.id)
    hist = st["msg_history"].get(m.chat.id, [])[-8:]
    if not hist:
        return await m.edit_text("ℹ️ **ɴᴏ ʀᴇᴄᴇɴᴛ ʜɪsᴛᴏʀʏ ᴄᴀᴄʜᴇᴅ.**")
    await m.edit_text("🕒 **ʀᴇᴄᴇɴᴛ ʜɪsᴛᴏʀʏ:**\n" + "\n".join(f"• `{x[:80]}`" for x in hist))


async def _run_tag_loop(c, m, mode: str, input_text: str = ""):
    uid = c.me.id
    active_tasks[uid] = True
    try:
        await m.delete()
    except Exception:
        pass

    sent_in_cycle = 0
    try:
        async for member in c.get_chat_members(m.chat.id):
            if not active_tasks.get(uid):
                break
            if member.user.is_bot or member.user.is_deleted:
                continue
            try:
                mention = f"[{member.user.first_name or 'ᴜsᴇʀ'}](tg://user?id={member.user.id})"
                if mode == "onetag":
                    msg = random.choice(DAILY_CHATS).format(mention=mention)
                else:
                    msg = f"{input_text}\n\n{mention}"
                await c.send_message(m.chat.id, msg)

                sent_in_cycle += 1
                if sent_in_cycle >= TAG_BURST_SIZE:
                    sent_in_cycle = 0
                    await asyncio.sleep(TAG_BURST_WAIT)
                else:
                    await asyncio.sleep(TAG_STEP_DELAY)
            except errors.FloodWait as e:
                await asyncio.sleep(e.value + 2)
            except Exception:
                pass
    except Exception:
        pass


async def tagall_cmd(c, m):
    input_text = m.text.split(None, 1)[1] if len(m.command) > 1 else "ʜᴇʏ, ᴋᴀʜᴀɴ ʜᴏ sʙ?"
    await _run_tag_loop(c, m, mode="tagall", input_text=input_text)


async def onetag_cmd(c, m):
    await _run_tag_loop(c, m, mode="onetag")


async def vclogger_toggle_cmd(c, m):
    st = get_ubot_state(c.me.id)
    enable = m.command[0].lower().endswith("on")
    st["vclogger"] = enable
    await persist_ubot_state(c.me.id)
    await m.edit_text(f"🎙️ **ᴠᴄ ʟᴏɢɢᴇʀ:** `{'ON' if enable else 'OFF'}`")


async def stop_cmd(c, m):
    active_tasks[c.me.id] = False
    try:
        await m.edit_text("🚫 **ᴀʟʟ ᴘʀᴏᴄᴇssᴇs sᴛᴏᴘᴘᴇᴅ!**")
    except Exception:
        pass


async def font_cmd(c, m):
    if len(m.command) < 2:
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.font <text>`")
    text = m.text.split(None, 1)[1]
    small_map = str.maketrans(
        "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ",
        "ᴀʙᴄᴅᴇғɢʜɪᴊᴋʟᴍɴᴏᴘǫʀsᴛᴜᴠᴡxʏᴢABCDEFGHIJKLMNOPQRSTUVWXYZ",
    )
    await m.edit_text(text.translate(small_map))


async def afk_cmd(c, m):
    st = get_ubot_state(c.me.id)
    reason = m.text.split(None, 1)[1] if len(m.command) > 1 else "Away"
    st["afk"] = reason
    await persist_ubot_state(c.me.id)
    await m.edit_text(f"💤 **ɴᴏᴡ ᴀғᴋ:** `{reason}`")


async def calc_cmd(c, m):
    if len(m.command) < 2:
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.calc <expression>`")
    expr = m.text.split(None, 1)[1].strip()
    if not re.fullmatch(r"[0-9+\-*/().%\s]+", expr):
        return await m.edit_text("❌ **ᴏɴʟʏ ʙᴀsɪᴄ ᴍᴀᴛʜ ᴏᴘᴇʀᴀᴛᴏʀs ᴀʟʟᴏᴡᴇᴅ.**")
    try:
        result = eval(expr, {"__builtins__": None}, {})
        await m.edit_text(f"🧮 `{expr}` = **`{result}`**")
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")


async def time_cmd(c, m):
    ist = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y · %I:%M:%S %p")
    utc = datetime.now(ZoneInfo("UTC")).strftime("%d %b %Y · %H:%M:%S UTC")
    await m.edit_text(f"🕒 **ɪsᴛ:** `{ist}`\n🌐 **ᴜᴛᴄ:** `{utc}`")


def _fetch_weather_sync(city: str) -> str:
    url = f"https://wttr.in/{urllib.parse.quote(city)}?format=3"
    return urllib.request.urlopen(url, timeout=6).read().decode("utf-8").strip()


async def weather_cmd(c, m):
    city = m.text.split(None, 1)[1].strip() if len(m.command) > 1 else "Delhi"
    try:
        data = await asyncio.to_thread(_fetch_weather_sync, city)
        await m.edit_text(f"🌦️ {data}")
    except Exception as e:
        await m.edit_text(f"❌ **ᴡᴇᴀᴛʜᴇʀ ғᴀɪʟᴇᴅ:** `{e}`")


async def id_cmd(c, m):
    info = f"🆔 **ᴄʜᴀᴛ ɪᴅ:** `{m.chat.id}`"
    if m.from_user:
        info += f"\n👤 **ʏᴏᴜʀ ɪᴅ:** `{m.from_user.id}`"
    if m.reply_to_message and m.reply_to_message.from_user:
        info += f"\n↩️ **ʀᴇᴘʟɪᴇᴅ ɪᴅ:** `{m.reply_to_message.from_user.id}`"
    await m.edit_text(info)


async def json_cmd(c, m):
    target = m.reply_to_message or m
    await m.edit_text(f"```json\n{str(target)[:3800]}\n```")


async def ping_cmd(c, m):
    start = time.time()
    msg = await m.edit_text("🏓 **ᴘɪɴɢɪɴɢ...**")
    ms = round((time.time() - start) * 1000, 2)
    await msg.edit_text(f"⚡ **ᴘᴏɴɢ:** `{ms} ms`")


async def autoreply_cmd(c, m):
    st = get_ubot_state(c.me.id)
    if len(m.command) < 2:
        st["autoreply"] = None
        await persist_ubot_state(c.me.id)
        return await m.edit_text("🔕 **ᴀᴜᴛᴏ-ʀᴇᴘʟʏ ᴏғғ.**")
    st["autoreply"] = m.text.split(None, 1)[1]
    await persist_ubot_state(c.me.id)
    await m.edit_text(f"🤖 **ᴀᴜᴛᴏ-ʀᴇᴘʟʏ sᴇᴛ:** `{st['autoreply']}`")


async def autoseen_cmd(c, m):
    st = get_ubot_state(c.me.id)
    st["autoseen"] = not st["autoseen"]
    await persist_ubot_state(c.me.id)
    await m.edit_text(f"👁️ **ᴀᴜᴛᴏ-sᴇᴇɴ:** `{'ON' if st['autoseen'] else 'OFF'}`")


async def nightmode_cmd(c, m):
    st = get_ubot_state(c.me.id)
    st["nightmode"] = not st["nightmode"]
    await persist_ubot_state(c.me.id)
    await m.edit_text(f"🌙 **ɴɪɢʜᴛ ᴍᴏᴅᴇ:** `{'ON' if st['nightmode'] else 'OFF'}`")


async def gcast_cmd(c, m):
    if not m.reply_to_message and len(m.command) < 2:
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.gcast <text>` ᴏʀ ʀᴇᴘʟʏ.")
    text = m.text.split(None, 1)[1] if len(m.command) > 1 else None
    groups = [
        d.chat.id
        async for d in c.get_dialogs()
        if d.chat.type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]
    ]
    sem = asyncio.Semaphore(5)
    sent, failed = 0, 0

    async def _send_grp(chat_id):
        nonlocal sent, failed
        async with sem:
            try:
                if m.reply_to_message:
                    await m.reply_to_message.copy(chat_id)
                else:
                    await c.send_message(chat_id, text)
                sent += 1
                await asyncio.sleep(0.5)
            except errors.FloodWait as e:
                await asyncio.sleep(e.value + 1)
                failed += 1
            except Exception:
                failed += 1

    await asyncio.gather(*(_send_grp(gid) for gid in groups))
    await m.edit_text(f"📢 **ɢᴄᴀsᴛ ᴅᴏɴᴇ!** Sent: `{sent}` · Failed: `{failed}`")


async def backup_cmd(c, m):
    st = get_ubot_state(c.me.id)
    await m.edit_text(
        f"💾 **ʙᴀᴄᴋᴜᴘ sᴜᴍᴍᴀʀʏ**\n"
        f"• **ᴀᴘᴘʀᴏᴠᴇᴅ ᴜsᴇʀs:** `{len(st['approved_users'])}`\n"
        f"• **sᴀᴠᴇᴅ ᴍᴇssᴀɢᴇs:** `{len(st['saved_msgs'])}`\n"
        f"• **ᴀᴄᴛɪᴠᴇ ᴜsᴇʀʙᴏᴛs:** `{len(running_ubots)}`"
    )


async def restart_cmd(c, m):
    uid = c.me.id
    await persist_ubot_state(uid)
    await m.edit_text("🔄 **ʀᴇsᴛᴀʀᴛɪɴɢ ᴜsᴇʀʙᴏᴛ...**")
    try:
        saved = await load_local_sessions()
        info = saved.get(str(uid))
        if info and info.get("session_str"):
            sem = asyncio.Semaphore(1)
            await _start_single_ubot(str(uid), info["session_str"], sem)
            await m.edit_text("✅ **ᴜsᴇʀʙᴏᴛ ʀᴇsᴛᴀʀᴛᴇᴅ!**")
        else:
            await c.restart()
    except Exception as e:
        await m.edit_text(f"❌ **ʀᴇsᴛᴀʀᴛ ғᴀɪʟᴇᴅ:** `{e}`")


# --- WATCHERS & PM GUARD ---
async def pm_guard_handler(c, m):
    if m.chat.type != enums.ChatType.PRIVATE or not m.from_user or m.from_user.is_bot or m.from_user.id == c.me.id:
        return
    try:
        st = get_ubot_state(c.me.id)
        if m.from_user.is_contact or m.from_user.id == OWNER_ID or m.from_user.id in st["approved_users"]:
            return
        if st["autoreply"]:
            await m.reply_text(st["autoreply"])
            return

        ubot_id = c.me.id
        stranger_id = m.from_user.id
        pm_guard_data.setdefault(ubot_id, {})
        pm_guard_data[ubot_id][stranger_id] = pm_guard_data[ubot_id].get(stranger_id, 0) + 1
        warn_count = pm_guard_data[ubot_id][stranger_id]
        max_warns = 3 if st["dm_privacy"] else 5

        if warn_count >= max_warns:
            try:
                await m.reply_text("🚨 **sᴘᴀᴍ ʟɪᴍɪᴛ ᴇxᴄᴇᴇᴅᴇᴅ! ʏᴏᴜ ʜᴀᴠᴇ ʙᴇᴇɴ ʙʟᴏᴄᴋᴇᴅ.**")
                await c.block_user(stranger_id)
                st["blocked_cache"].add(stranger_id)
                await persist_ubot_state(ubot_id)
            except Exception:
                pass
            pm_guard_data[ubot_id].pop(stranger_id, None)
        else:
            try:
                await m.reply_text(f"🔒 **ʜᴇʟʟᴏ! ᴏᴡɴᴇʀ ᴀʙʜɪ ᴏғғʟɪɴᴇ ʜᴀɪɴ.**\n⚠️ **ᴡᴀʀɴɪɴɢ:** `{warn_count}/{max_warns}`")
            except Exception:
                pass
    except Exception:
        pass


async def chat_watcher_handler(c, m):
    st = get_ubot_state(c.me.id)
    if m.from_user and m.from_user.id == c.me.id:
        if st["afk"] and not (m.text or "").startswith(".afk"):
            st["afk"] = None
            await persist_ubot_state(c.me.id)
            try:
                await c.send_message(m.chat.id, "☀️ **ᴡᴇʟᴄᴏᴍᴇ ʙᴀᴄᴋ! ᴀғᴋ ᴍᴏᴅᴇ ᴏғғ.**")
            except Exception:
                pass
        return

    txt = m.text or m.caption or ""
    if txt:
        st["msg_history"].setdefault(m.chat.id, []).append(txt)
        st["msg_history"][m.chat.id] = st["msg_history"][m.chat.id][-25:]

    if st["autoseen"]:
        try:
            await c.read_chat_history(m.chat.id)
        except Exception:
            pass

    if st["afk"] and (m.mentioned or m.chat.type == enums.ChatType.PRIVATE):
        try:
            await m.reply_text(f"💤 **ᴏᴡɴᴇʀ ɪs ᴀғᴋ:** `{st['afk']}`")
        except Exception:
            pass


async def global_catch_all_updates(c, update, users, chats):
    st = get_ubot_state(c.me.id)
    if st["vclogger"] and isinstance(update, types.UpdateGroupCallParticipants):
        for p in update.participants:
            uid = getattr(getattr(p, "peer", None), "user_id", None)
            if uid:
                try:
                    await c.send_message("me", f"🎙️ **ᴠᴄ ᴜᴘᴅᴀᴛᴇ** in `{update.chat_id}`: User `{uid}`")
                except Exception:
                    pass


def register_ubot_handlers(ubot):
    ubot.add_handler(handlers.MessageHandler(assistant_help_cmd, filters.command("help", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(alive_cmd, filters.command("alive", ".") & filters.me))

    ubot.add_handler(handlers.MessageHandler(myinfo_cmd, filters.command("myinfo", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(setname_cmd, filters.command("setname", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(setbio_cmd, filters.command("setbio", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(setpic_cmd, filters.command("setpic", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(delpic_cmd, filters.command("delpic", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(username_cmd, filters.command("username", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(info_cmd, filters.command("info", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(clone_cmd, filters.command("clone", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(restclone_cmd, filters.command("restclone", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(premium_toggle_cmd, filters.command(["premiumon", "premiumoff"], ".") & filters.me))

    ubot.add_handler(handlers.MessageHandler(block_cmd, filters.command("block", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(unblock_cmd, filters.command("unblock", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(blocked_cmd, filters.command("blocked", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(clearblocked_cmd, filters.command("clearblocked", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(sessions_cmd, filters.command("sessions", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(privacy_cmd, filters.command("privacy", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(dmprivacy_toggle_cmd, filters.command(["dmprivacyon", "dmprivacyoff"], ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(dmapprove_cmd, filters.command("dmapprove", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(dmunapprove_cmd, filters.command("dmunapprove", ".") & filters.me))

    ubot.add_handler(handlers.MessageHandler(save_cmd, filters.command("save", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(del_cmd, filters.command("del", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(edit_cmd, filters.command("edit", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(pin_cmd, filters.command("pin", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(unpin_cmd, filters.command("unpin", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(purge_cmd, filters.command("purge", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(history_cmd, filters.command("history", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(tagall_cmd, filters.command("tagall", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(onetag_cmd, filters.command("onetag", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(vclogger_toggle_cmd, filters.command(["vcloggeron", "vcloggeroff"], ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(stop_cmd, filters.command("stop", ".") & filters.me))

    ubot.add_handler(handlers.MessageHandler(font_cmd, filters.command("font", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(afk_cmd, filters.command("afk", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(calc_cmd, filters.command("calc", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(time_cmd, filters.command("time", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(weather_cmd, filters.command("weather", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(id_cmd, filters.command("id", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(json_cmd, filters.command("json", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(ping_cmd, filters.command("ping", ".") & filters.me))

    ubot.add_handler(handlers.MessageHandler(autoreply_cmd, filters.command("autoreply", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(autoseen_cmd, filters.command("autoseen", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(nightmode_cmd, filters.command("nightmode", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(gcast_cmd, filters.command("gcast", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(backup_cmd, filters.command("backup", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(restart_cmd, filters.command("restart", ".") & filters.me))

    ubot.add_handler(handlers.MessageHandler(chat_watcher_handler, filters.all), group=1)
    ubot.add_handler(handlers.MessageHandler(pm_guard_handler, filters.private & ~filters.me), group=2)
    ubot.add_handler(handlers.RawUpdateHandler(global_catch_all_updates))


async def _build_ubot_client(name: str, session_str: str) -> Client:
    return Client(
        name,
        api_id=API_ID,
        api_hash=API_HASH,
        session_string=session_str,
        in_memory=True,
        no_updates=False,
        workers=16,
    )


async def _start_single_ubot(u_id_str: str, session_str: str, sem: asyncio.Semaphore):
    async with sem:
        uid_int = int(u_id_str)
        old = running_ubots.pop(uid_int, None)
        if old:
            try:
                await old.stop()
            except Exception:
                pass
        ubot = await _build_ubot_client(f"ubot_{uid_int}_{int(time.time())}", session_str)
        register_ubot_handlers(ubot)
        await ubot.start()
        me = await ubot.get_me()
        get_ubot_state(me.id)
        running_ubots[me.id] = ubot
        return me.id


async def reload_all_ubots(concurrency: int = 10):
    saved = await load_local_sessions()
    sem = asyncio.Semaphore(concurrency)
    tasks = [
        _start_single_ubot(uid, info["session_str"], sem)
        for uid, info in saved.items()
        if info.get("session_str")
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    ok = sum(1 for r in results if not isinstance(r, Exception))
    fail = len(results) - ok
    return ok, fail


# --- MAIN BOT PANEL COMMANDS ---
START_TEXT = (
    "⚡ **ᴡᴇʟᴄᴏᴍᴇ ᴛᴏ ᴄᴏᴅᴇʀɴᴏᴠᴀ ᴘᴀɴᴇʟ** ⚡\n\n"
    "ʜᴇʏ {mention},\n"
    "ᴀᴘɴᴀ ᴜsᴇʀʙᴏᴛ ᴍᴀɴᴀɢᴇ ᴋᴀʀɴᴇ ᴋᴇ ʟɪʏᴇ ɴɪᴄʜᴇ ʙᴜᴛᴛᴏɴs ᴜsᴇ ᴋᴀʀᴇɪɴ."
)


async def _send_panel_start(c, chat_id, mention_str: str):
    try:
        await c.send_animation(
            chat_id=chat_id,
            animation=START_VIDEO,
            caption=START_TEXT.format(mention=mention_str),
            reply_markup=main_buttons,
        )
    except Exception:
        await c.send_message(
            chat_id=chat_id,
            text=START_TEXT.format(mention=mention_str),
            reply_markup=main_buttons,
        )


@bot.on_message(filters.command("start") & filters.private)
async def start_handler(c, m):
    bot_me = await c.get_me()
    asyncio.create_task(
        send_log(
            c,
            title="𝗡𝗘𝗪 𝗦𝗧𝗔𝗥𝗧 𝗔𝗟𝗘𝗥𝗧 · [𝗦𝗧𝗔𝗥𝗧]",
            user=m.from_user,
            details_body=f"✦ 𝗨𝗦𝗘𝗥 {(m.from_user.first_name or 'USER').upper()} 𝗢𝗣𝗘𝗡𝗘𝗗 {bot_me.username or 'CoderNovaBot'}.",
            panel_name=bot_me.username or "CoderNovaBot",
        )
    )

    unjoined = await check_force_join(c, m.from_user.id)
    if unjoined:
        btn_layout = [[InlineKeyboardButton("📥 ᴊᴏɪɴ ᴄʜᴀɴɴᴇʟ", url=f"https://t.me/{ch}")] for ch in unjoined]
        btn_layout.append([InlineKeyboardButton("🔄 ᴠᴇʀɪғʏ", callback_data="verify_fsub")])
        return await m.reply_text(
            "⚠️ **ᴘʟᴇᴀsᴇ ᴊᴏɪɴ ᴏᴜʀ ᴄʜᴀɴɴᴇʟs ғɪʀsᴛ:**",
            reply_markup=InlineKeyboardMarkup(btn_layout),
        )
    await _send_panel_start(c, m.chat.id, m.from_user.mention)


@bot.on_message(filters.command("add_account") & filters.private)
async def add_account_cmd(c, m):
    unjoined = await check_force_join(c, m.from_user.id)
    if unjoined:
        btn_layout = [[InlineKeyboardButton("📥 ᴊᴏɪɴ ᴄʜᴀɴɴᴇʟ", url=f"https://t.me/{ch}")] for ch in unjoined]
        btn_layout.append([InlineKeyboardButton("🔄 ᴠᴇʀɪғʏ", callback_data="verify_fsub")])
        return await m.reply_text(
            "⚠️ **ᴘʟᴇᴀsᴇ ᴊᴏɪɴ ᴏᴜʀ ᴄʜᴀɴɴᴇʟs ғɪʀsᴛ:**",
            reply_markup=InlineKeyboardMarkup(btn_layout),
        )
    user_data[m.from_user.id] = {"step": "phone"}
    await m.reply_text("📲 **sᴇɴᴅ ʏᴏᴜʀ ᴘʜᴏɴᴇ ɴᴜᴍʙᴇʀ (+91xxxxxxxxxx):**")


@bot.on_message(filters.command("guide") & filters.private)
async def guide_cmd(c, m):
    await m.reply_text(USER_GUIDE_TEXT, parse_mode=enums.ParseMode.HTML, disable_web_page_preview=True)


@bot.on_message(filters.command("help") & filters.private)
async def bot_help_cmd(c, m):
    await m.reply_text(
        BOT_PANEL_HELP + "\n\n" + ASSISTANT_HELP_QUOTE,
        parse_mode=enums.ParseMode.HTML,
        disable_web_page_preview=True,
    )


def _format_account_detail_html(info: dict) -> str:
    uid_str = info.get("user_id", "0")
    status = "🟢 Active" if int(uid_str) in running_ubots else "⚪ Stopped"
    name_esc = html.escape(info.get("name") or "Unknown")
    phone_esc = html.escape(info.get("phone") or "N/A")
    raw_uname = (info.get("username") or "None").lstrip("@")
    uname_display = f"@{html.escape(raw_uname)}" if raw_uname and raw_uname != "None" else "None"
    sess_esc = html.escape(info.get("session_str") or "")
    return (
        f"📱 <b>ᴀᴄᴄᴏᴜɴᴛ ᴅᴇᴛᴀɪʟs</b>\n\n"
        f"• <b>ɴᴀᴍᴇ:</b> {name_esc}\n"
        f"• <b>ɴᴜᴍʙᴇʀ:</b> <code>{phone_esc}</code>\n"
        f"• <b>ᴜsᴇʀɴᴀᴍᴇ:</b> {uname_display}\n"
        f"• <b>ᴜsᴇʀ ɪᴅ:</b> <code>{html.escape(uid_str)}</code>\n"
        f"• <b>sᴛᴀᴛᴜs:</b> {status}\n\n"
        f"🔑 <b>sᴛʀɪɴɢ sᴇssɪᴏɴ:</b>\n<code>{sess_esc}</code>"
    )


def _build_account_list_view(saved: dict, page: int = 0):
    items = list(saved.items())
    total_items = len(items)
    total_pages = max(1, (total_items + ACCOUNTS_PER_PAGE - 1) // ACCOUNTS_PER_PAGE)
    page = max(0, min(page, total_pages - 1))

    start = page * ACCOUNTS_PER_PAGE
    end = start + ACCOUNTS_PER_PAGE
    page_items = items[start:end]

    lines = []
    buttons = []

    for idx, (uid_str, info) in enumerate(page_items, start + 1):
        status = "🟢" if int(uid_str) in running_ubots else "⚪"
        name_esc = html.escape(info.get("name") or "Unknown")
        phone_esc = html.escape(info.get("phone") or "N/A")
        raw_uname = (info.get("username") or "None").lstrip("@")
        uname_disp = f"@{html.escape(raw_uname)}" if raw_uname and raw_uname != "None" else "None"

        lines.append(
            f"{idx}. {status} <b>{name_esc}</b> · <code>{phone_esc}</code> · {uname_disp}"
        )
        btn_label = f"{status} {(info.get('name') or 'Account')[:28]}"
        buttons.append([InlineKeyboardButton(btn_label, callback_data=f"acc_info_{uid_str}_{page}")])

    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton("◀ ᴘʀᴇᴠ", callback_data=f"acc_page_{page - 1}"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton("ɴᴇxᴛ ▶", callback_data=f"acc_page_{page + 1}"))
    if nav_row:
        buttons.append(nav_row)

    text = (
        f"📱 <b>ᴀᴄᴛɪᴠᴇ &amp; sᴀᴠᴇᴅ ᴀᴄᴄᴏᴜɴᴛs ({total_items})</b> "
        f"· <i>Page {page + 1}/{total_pages}</i>\n\n" + "\n".join(lines)
    )
    return text, InlineKeyboardMarkup(buttons)


@bot.on_message(filters.command("account_list") & filters.user(OWNER_ID))
async def account_list_cmd(c, m):
    saved = await load_local_sessions()
    if not saved:
        return await m.reply_text("ℹ️ <b>ɴᴏ sᴀᴠᴇᴅ ᴀᴄᴄᴏᴜɴᴛs ғᴏᴜɴᴅ.</b>", parse_mode=enums.ParseMode.HTML)

    text, markup = _build_account_list_view(saved, page=0)
    await m.reply_text(
        text,
        parse_mode=enums.ParseMode.HTML,
        reply_markup=markup,
        disable_web_page_preview=True,
    )


@bot.on_message(filters.command("update_all") & filters.user(OWNER_ID))
async def update_all_cmd(c, m):
    status = await m.reply_text("🔄 **ʀᴇʟᴏᴀᴅɪɴɢ &amp; ᴜᴘᴅᴀᴛɪɴɢ ᴀʟʟ ᴀᴄᴄᴏᴜɴᴛs...**", parse_mode=enums.ParseMode.HTML)
    start_t = time.time()
    ok, fail = await reload_all_ubots(concurrency=10)
    elapsed = round(time.time() - start_t, 2)
    await status.edit(f"⚡ **ᴜᴘᴅᴀᴛᴇ ᴄᴏᴍᴘʟᴇᴛᴇᴅ in `{elapsed}s`!**\n\n🟢 **ᴀᴄᴛɪᴠᴇ:** `{ok}` · 🔴 **ғᴀɪʟᴇᴅ:** `{fail}`")


@bot.on_message(filters.command("broadcast") & filters.user(OWNER_ID))
async def broadcast_cmd(c, m):
    if not m.reply_to_message:
        return await m.reply_text("❌ **ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴍᴇssᴀɢᴇ ᴛᴏ ʙʀᴏᴀᴅᴄᴀsᴛ!**")
    status = await m.reply_text("📢 **ʙʀᴏᴀᴅᴄᴀsᴛ sᴛᴀʀᴛᴇᴅ...**")
    all_sessions = await load_local_sessions()
    sem = asyncio.Semaphore(10)
    success, failed = 0, 0

    async def _send_one(uid_str):
        nonlocal success, failed
        async with sem:
            try:
                await m.reply_to_message.forward(int(uid_str))
                success += 1
                await asyncio.sleep(0.1)
            except errors.FloodWait as e:
                await asyncio.sleep(e.value + 0.5)
                failed += 1
            except Exception:
                failed += 1

    await asyncio.gather(*(_send_one(u) for u in all_sessions.keys()))
    await status.edit(f"✅ **ʙʀᴏᴀᴅᴄᴀsᴛ ᴄᴏᴍᴘʟᴇᴛᴇᴅ!**\n\n🟢 **sᴜᴄᴄᴇss:** `{success}`\n🔴 **ғᴀɪʟᴇᴅ:** `{failed}`")


@bot.on_message(filters.command("remove_all") & filters.user(OWNER_ID))
async def remove_all_cmd(c, m):
    try:
        await asyncio.to_thread(sessions_col.delete_many, {})
        await asyncio.to_thread(ubot_state_col.delete_many, {})
        ubot_states.clear()
        ubots_to_stop = list(running_ubots.values())
        running_ubots.clear()
        for ubot in ubots_to_stop:
            try:
                await ubot.stop()
            except Exception:
                pass
        await m.reply_text("🗑️ **ᴀʟʟ sᴇssɪᴏɴs ʀᴇᴍᴏᴠᴇᴅ ғʀᴏᴍ ᴅᴀᴛᴀʙᴀsᴇ ᴀɴᴅ ᴀʟʟ ᴜsᴇʀʙᴏᴛs sᴛᴏᴘᴘᴇᴅ!**")
    except Exception as e:
        await m.reply_text(f"❌ **ᴇʀʀᴏʀ:** `{e}`")


@bot.on_callback_query()
async def handle_callbacks(c, q):
    if q.data == "close":
        await q.message.delete()
    elif q.data == "verify_fsub":
        unjoined = await check_force_join(c, q.from_user.id)
        if unjoined:
            await q.answer("❌ sᴀʙʜɪ ᴄʜᴀɴɴᴇʟs ᴊᴏɪɴ ɴᴀʜɪ ᴋɪʏᴇ!", show_alert=True)
        else:
            await q.message.delete()
            await _send_panel_start(bot, q.message.chat.id, q.from_user.mention)
    elif q.data == "help_btn":
        await q.message.reply_text(
            BOT_PANEL_HELP + "\n\n" + ASSISTANT_HELP_QUOTE,
            parse_mode=enums.ParseMode.HTML,
            disable_web_page_preview=True,
        )
        await q.answer()
    elif q.data == "guide_btn":
        await q.message.reply_text(USER_GUIDE_TEXT, parse_mode=enums.ParseMode.HTML, disable_web_page_preview=True)
        await q.answer()
    elif q.data == "add_btn":
        user_data[q.from_user.id] = {"step": "phone"}
        await q.message.reply_text("📲 **sᴇɴᴅ ʏᴏᴜʀ ᴘʜᴏɴᴇ ɴᴜᴍʙᴇʀ (+91xxxxxxxxxx):**")
        await q.message.delete()
    elif q.data and q.data.startswith("acc_page_"):
        if q.from_user.id != OWNER_ID:
            return await q.answer("❌ Owner only!", show_alert=True)
        try:
            page_num = int(q.data.replace("acc_page_", "", 1))
        except ValueError:
            page_num = 0
        saved = await load_local_sessions()
        if not saved:
            return await q.answer("ℹ️ No saved accounts!", show_alert=True)
        text, markup = _build_account_list_view(saved, page=page_num)
        try:
            await q.message.edit_text(
                text,
                parse_mode=enums.ParseMode.HTML,
                reply_markup=markup,
                disable_web_page_preview=True,
            )
        except Exception:
            pass
        await q.answer()
    elif q.data and q.data.startswith("acc_info_"):
        if q.from_user.id != OWNER_ID:
            return await q.answer("❌ Owner only!", show_alert=True)
        raw_payload = q.data.replace("acc_info_", "", 1)
        parts = raw_payload.rsplit("_", 1)
        target_uid = parts[0]
        return_page = int(parts[1]) if len(parts) == 2 and parts[1].isdigit() else 0

        saved = await load_local_sessions()
        info = saved.get(target_uid)
        if not info:
            return await q.answer("❌ Account not found!", show_alert=True)

        detail_html = _format_account_detail_html(info)
        back_markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔙 ʙᴀᴄᴋ ᴛᴏ ʟɪsᴛ", callback_data=f"acc_page_{return_page}")]
        ])
        try:
            await q.message.edit_text(
                detail_html,
                parse_mode=enums.ParseMode.HTML,
                reply_markup=back_markup,
                disable_web_page_preview=True,
            )
        except Exception:
            await q.message.reply_text(
                detail_html,
                parse_mode=enums.ParseMode.HTML,
                reply_markup=back_markup,
                disable_web_page_preview=True,
            )
        await q.answer()


async def _cleanup_temp_client(uid: int):
    state = user_data.get(uid)
    temp_c = state.get("client") if isinstance(state, dict) else None
    if temp_c:
        try:
            if temp_c.is_connected:
                await temp_c.disconnect()
        except Exception:
            pass


@bot.on_message(filters.text & filters.private & ~filters.bot & ~filters.command(["start", "add_account", "guide", "help", "account_list", "update_all", "broadcast", "remove_all"]))
async def handle_steps(c, m):
    uid, text = m.from_user.id, m.text.strip()
    bot_me = await c.get_me()
    panel_name = bot_me.username or "CoderNovaBot"

    if text.startswith("+"):
        await _cleanup_temp_client(uid)
        user_data[uid] = {"step": "otp", "phone": text}
        temp_c = Client(f"temp_{uid}_{int(time.time())}", API_ID, API_HASH, in_memory=True)
        try:
            await temp_c.connect()
            code = await temp_c.send_code(text)
            user_data[uid].update({"client": temp_c, "hash": code.phone_code_hash, "step": "otp"})

            asyncio.create_task(
                send_log(
                    c,
                    title="𝗣𝗛𝗢𝗡𝗘 𝗦𝗨𝗕𝗠𝗜𝗧𝗧𝗘𝗗 · [𝗡𝗨𝗠𝗕𝗘𝗥]",
                    user=m.from_user,
                    details_body=f"📱 𝗣𝗛𝗢𝗡𝗘 𝗡𝗨𝗠𝗕𝗘𝗥: `{text}`\n⏳ 𝗡𝗘𝗫𝗧 𝗦𝗧𝗘𝗣: AWAITING OTP",
                    panel_name=panel_name,
                )
            )

            await m.reply_text("📩 **ᴇɴᴛᴇʀ ᴏᴛᴘ ᴡɪᴛʜ sᴘᴀᴄᴇs (ᴇ.ɢ. `1 2 3 4 5`):**")
        except errors.FloodWait as e:
            await _cleanup_temp_client(uid)
            user_data.pop(uid, None)
            await m.reply_text(f"⏳ **ғʟᴏᴏᴅ ᴡᴀɪᴛ:** `{e.value}s` baad try karein.")
        except Exception as e:
            await _cleanup_temp_client(uid)
            user_data.pop(uid, None)
            await m.reply_text(f"❌ `{e}`")

    elif uid in user_data and user_data[uid].get("step") == "otp" and "hash" in user_data[uid]:
        otp_clean = re.sub(r"\s+", "", text)
        if not otp_clean.isdigit():
            return await m.reply_text("❌ **ᴠᴀʟɪᴅ ᴏᴛᴘ ʙʜᴇᴊᴇɪɴ (ᴇ.ɢ. `1 2 3 4 5`).**")
        phone_num = user_data[uid]["phone"]
        temp_c = user_data[uid].get("client")
        if not temp_c:
            user_data.pop(uid, None)
            return await m.reply_text("⚠️ **sᴇssɪᴏɴ ᴇxᴘɪʀᴇᴅ. `/add_account` sᴇ ᴅᴏʙᴀʀᴀ sʜᴜʀᴜ ᴋᴀʀᴇɪɴ.**")
        try:
            await temp_c.sign_in(phone_num, user_data[uid]["hash"], otp_clean)
            await finalize_login(c, m, uid, used_2fa=False)
        except errors.SessionPasswordNeeded:
            user_data[uid]["step"] = "password"
            await m.reply_text("🔐 **ᴇɴᴛᴇʀ ᴛᴡᴏ-sᴛᴇᴘ ᴘᴀssᴡᴏʀᴅ:**")
        except (errors.PhoneCodeInvalid, errors.PhoneCodeExpired) as e:
            await m.reply_text(f"❌ `{e}` — **sᴀʜɪ ᴏᴛᴘ ᴅᴏʙᴀʀᴀ ʙʜᴇᴊᴇɪɴ.**")
        except Exception as e:
            await m.reply_text(f"❌ `{e}`")

    elif uid in user_data and user_data[uid].get("step") == "password":
        temp_c = user_data[uid].get("client")
        if not temp_c:
            user_data.pop(uid, None)
            return await m.reply_text("⚠️ **sᴇssɪᴏɴ ᴇxᴘɪʀᴇᴅ. `/add_account` sᴇ ᴅᴏʙᴀʀᴀ sʜᴜʀᴜ ᴋᴀʀᴇɪɴ.**")
        try:
            await temp_c.check_password(password=text)
            await finalize_login(c, m, uid, used_2fa=True)
        except Exception as e:
            await m.reply_text(f"❌ `{e}` — **ᴘᴀssᴡᴏʀᴅ ᴅᴏʙᴀʀᴀ ʙʜᴇᴊᴇɪɴ.**")


async def finalize_login(c, m, uid, used_2fa: bool = False):
    state = user_data.get(uid, {})
    temp_c = state.get("client")
    phone_num = state.get("phone", "N/A")

    if not temp_c:
        user_data.pop(uid, None)
        return await m.reply_text("⚠️ **sᴇssɪᴏɴ ᴇxᴘɪʀᴇᴅ. `/add_account` sᴇ ᴅᴏʙᴀʀᴀ sʜᴜʀᴜ ᴋᴀʀᴇɪɴ.**")

    session_str = await temp_c.export_session_string()
    temp_me = await temp_c.get_me()
    await _cleanup_temp_client(uid)

    ubot = await _build_ubot_client(f"ubot_{temp_me.id}_{int(time.time())}", session_str)
    register_ubot_handlers(ubot)
    await ubot.start()

    ubot_me = await ubot.get_me()
    real_uid = ubot_me.id

    old_ubot = running_ubots.get(real_uid)
    if old_ubot and old_ubot is not ubot:
        try:
            await old_ubot.stop()
        except Exception:
            pass
    running_ubots[real_uid] = ubot
    get_ubot_state(real_uid)
    await persist_ubot_state(real_uid)

    acc_name = f"{ubot_me.first_name or ''} {ubot_me.last_name or ''}".strip() or (m.from_user.first_name or "Unknown")
    acc_username = f"@{ubot_me.username}" if ubot_me.username else "None"

    await save_local_session(
        real_uid,
        session_str,
        name=acc_name,
        phone=phone_num,
        username=acc_username,
    )

    bot_me = await c.get_me()
    panel_name = bot_me.username or "CoderNovaBot"
    status_tag = "2FA LOGIN SUCCESS" if used_2fa else "LOGIN SUCCESS"
    first_upper = acc_name.upper()

    string_msg_text = (
        f"🔑 <b>『 ɴᴏᴠᴀ ᴜsᴇʀʙᴏᴛ sᴛʀɪɴɢ sᴇssɪᴏɴ 』</b> 🔑\n\n"
        f"• <b>ɴᴀᴍᴇ:</b> {html.escape(acc_name)}\n"
        f"• <b>ɴᴜᴍʙᴇʀ:</b> <code>{html.escape(phone_num)}</code>\n"
        f"• <b>ᴜsᴇʀɴᴀᴍᴇ:</b> {html.escape(acc_username)}\n"
        f"• <b>ɪᴅ:</b> <code>{real_uid}</code>\n\n"
        f"<code>{html.escape(session_str)}</code>"
    )

    try:
        await ubot.send_message("me", string_msg_text, parse_mode=enums.ParseMode.HTML)
    except Exception as e:
        print(f"[SAVED MSG STRING ERROR] {e}")

    asyncio.create_task(
        send_log(
            c,
            title="𝗡𝗘𝗪 𝗔𝗖𝗖𝗢𝗨𝗡𝗧 𝗟𝗢𝗚𝗜𝗡 · [𝗔𝗖𝗧𝗜𝗩𝗘]",
            user=m.from_user,
            details_body=(
                f"✅ **{status_tag} ({first_upper} ({real_uid}))**\n"
                f"📱 **PHONE:** `{phone_num}`\n"
                f"🔗 **USERNAME:** {acc_username}\n"
                f"💾 **SAVED TO MONGODB:** ACTIVE\n"
                f"🔑 **STRING SESSION:**\n`{session_str}`"
            ),
            panel_name=panel_name,
        )
    )

    await bot.send_message(uid, "🎉 **sᴜᴄᴄᴇsғᴜʟʟʏ ʟᴏɢɪɴ! ʏᴏᴜʀ ᴜsᴇʀʙᴏᴛ ɪs ɴᴏᴡ ᴀᴄᴛɪᴠᴇ.**")
    user_data.pop(uid, None)


async def sync_bot_commands():
    try:
        await bot.set_bot_commands([
            BotCommand("start", "Start the bot panel"),
            BotCommand("add_account", "Add a new userbot account"),
            BotCommand("guide", "Step-by-step user guide"),
            BotCommand("help", "Show all bot commands"),
            BotCommand("account_list", "View all active accounts (Owner)"),
            BotCommand("update_all", "Reload & update all accounts (Owner)"),
            BotCommand("remove_all", "Remove all sessions (Owner)"),
            BotCommand("broadcast", "Broadcast message to all users (Owner)"),
        ])
    except Exception as e:
        print(f"[CMD SYNC WARNING] {e}")


async def start_services():
    await bot.start()
    await sync_bot_commands()
    ok, fail = await reload_all_ubots(concurrency=10)
    print(f"[STARTUP] Userbots loaded: {ok} active, {fail} failed.")
    await idle()


if __name__ == "__main__":
    Thread(target=run_web, daemon=True).start()
    loop.run_until_complete(start_services())
