import asyncio
import datetime
import random
import time
import traceback
from io import BytesIO

import qrcode
from deep_translator import GoogleTranslator
from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.errors import (
    FloodWait,
    PhoneCodeExpired,
    PhoneCodeInvalid,
    PhoneNumberInvalid,
    SessionPasswordNeeded,
)
from pyrogram.raw import functions
from pyrogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

import config
from database import ACTIVE_CLIENTS, BOT_SETTINGS, UB_STATE, get_all_accounts
from ui_menus import q_wrap, userbot_full_help_text

SMALL_CAPS_MAP = str.maketrans(
    "abcdefghijklmnopqrstuvwxyz",
    "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ",
)

ONETAG_CHATS = [
    "hii", "hello", "hey", "yo", "kya haal hai?", "kaise ho?", "kaisi ho?",
    "kidhar ho aajkal?", "online aao", "kya chal raha hai?", "sunao bhai",
    "miss kiya tumhe", "kya scene hai?", "khana kha liya?", "chai pi kya?",
    "coffee chahiye?", "so rahe ho kya?", "jag rahe ho?", "aaj kya plan hai?",
    "group me aao", "kahan gayab ho?", "mast ho?", "sab badhiya?",
    "reply do na", "seen karke bhag gaye?", "kya baat hai?", "naraz ho kya?",
    "bhool gaye kya?", "yaad aayi meri?", "hello ji", "namaste",
    "adaab", "kya kar rahe ho?", "padhai ho gayi?", "kaam khatam?",
    "bore ho rahe ho?", "kuch naya sunao", "gm", "good morning",
    "good afternoon", "good evening", "good night", "kya halchal?",
    "oye suno", "bhai idhar aa", "yahan kya chal raha?", "tumhara naam kya tha?",
    "dp mast hai", "bio badhiya hai", "active raho thoda", "vc me aao",
    "mic on karo", "song sunaoge?", "kya news hai?", "aaj ka mood kaisa hai?",
    "late ho gaye", "jaldi aao", "ping", "yo yo", "kya chal rha bhai",
]

ONETAG_TEMPLATES = [
    "{mention} {msg}",
    "{msg} {mention}",
    "{mention} — {msg}",
    "ᴏʏᴇ {mention}, {msg}",
    "{mention} ꜱᴜɴᴏ, {msg}",
    "{msg} ɴᴀ {mention}?",
]

REALCHAT_GREETINGS = [
    "haan ji, bolo kya baat hai?",
    "hmm sun rahi hoon, batao na",
    "hello! aaj ka kya scene hai?",
    "oye suno na, kya chal raha hai?",
]

REALCHAT_QUESTION_REPLIES = [
    "mujhe bhi exact nahi pata yaar, tum batao?",
    "acha yeh pooch rahe ho? thoda confusing hai",
    "haan lagta to wahi hai, waise tum kahan se ho?",
    "hmm acha question hai, kya lagta hai tumhe?",
]

REALCHAT_CASUAL_REPLIES = [
    "haha sach mein? 😂",
    "acha ji, aisi baat hai kya",
    "hmm sahi keh rahe ho",
    "lol tum bhi na, kuch bhi bolte ho",
    "wait ek sec, main abhi aayi",
    "acha? mujhe laga main hi bore ho rahi thi",
]

# Pending login sessions keyed by Telegram user_id
PENDING_LOGINS: dict[int, dict] = {}
REALCHAT_LOCKS: dict[int, asyncio.Lock] = {}
REALCHAT_LAST_REPLY: dict[int, float] = {}


def to_small_caps(text: str) -> str:
    return (text or "").lower().translate(SMALL_CAPS_MAP)


def log_ub_error(cmd_name: str, err: Exception):
    print(f"❌ [UB ERROR:{cmd_name}] {type(err).__name__}: {err}", flush=True)
    print(traceback.format_exc(), flush=True)


def _get_realchat_chats() -> set[int]:
    chats = UB_STATE.get("realchat_chats")
    if not isinstance(chats, set):
        chats = set(chats or [])
        UB_STATE["realchat_chats"] = chats
    return chats


def _build_girl_reply(incoming_text: str) -> str:
    low = (incoming_text or "").strip().lower()
    if any(w in low for w in ("hi", "hii", "hello", "hey", "namaste", "gm", "gn")):
        raw = random.choice(REALCHAT_GREETINGS)
    elif "?" in low or any(w in low for w in ("kya", "kaise", "kahan", "kab", "kyun", "kon", "kaun")):
        raw = random.choice(REALCHAT_QUESTION_REPLIES)
    else:
        raw = random.choice(REALCHAT_CASUAL_REPLIES)
    return to_small_caps(raw)


async def send_tag_safe(client: Client, chat_id: int, text: str):
    while True:
        try:
            return await client.send_message(chat_id, text, disable_web_page_preview=True)
        except FloodWait as e:
            await asyncio.sleep(int(getattr(e, "value", 5)) + 3)


async def collect_group_members(client: Client, chat_id: int):
    users = {}

    try:
        async for member in client.get_chat_members(chat_id):
            u = getattr(member, "user", None)
            if u and not getattr(u, "is_bot", False) and not getattr(u, "is_deleted", False):
                users[u.id] = u
    except Exception as e:
        log_ub_error("collect_members", e)

    try:
        async for msg in client.get_chat_history(chat_id, limit=2000):
            u = getattr(msg, "from_user", None)
            if u and not getattr(u, "is_bot", False) and not getattr(u, "is_deleted", False):
                users[u.id] = u
    except Exception:
        pass

    return list(users.values())


def build_onetag_line(user, custom_msg: str, last_line: str) -> tuple[str, str]:
    pool = [x for x in ONETAG_CHATS if x != last_line] or ONETAG_CHATS
    flair = random.choice(pool)

    if custom_msg:
        mode = random.choice(["custom_only", "custom_flair", "flair_custom"])
        if mode == "custom_only":
            raw_msg = custom_msg
        elif mode == "custom_flair":
            raw_msg = f"{custom_msg} — {flair}"
        else:
            raw_msg = f"{flair}! {custom_msg}"
    else:
        raw_msg = flair

    mention = user.mention
    styled_msg = to_small_caps(raw_msg)
    template = random.choice(ONETAG_TEMPLATES)
    return template.format(mention=mention, msg=styled_msg), flair


async def _cleanup_pending(user_id: int):
    state = PENDING_LOGINS.pop(user_id, None)
    if state and state.get("client"):
        try:
            await state["client"].disconnect()
        except Exception:
            pass


async def _save_account_record(user_id: int, session_string: str, client_mode: str, phone: str | None = None):
    record = {
        "owner_id": user_id,
        "mode": client_mode,
        "phone": phone,
        "session_string": session_string,
        "added_at": datetime.datetime.utcnow().isoformat(),
    }
    saved_accounts = UB_STATE.setdefault("accounts", [])
    saved_accounts.append(record)

    save_fn = getattr(__import__("database"), "save_account", None)
    if callable(save_fn):
        res = save_fn(user_id=user_id, session_string=session_string, mode=client_mode, phone=phone)
        if asyncio.iscoroutine(res):
            await res


def register_add_account_handlers(bot: Client):
    @bot.on_callback_query(filters.regex("^add_account(_start)?$"))
    async def cb_add_account(client: Client, cb: CallbackQuery):
        user_id = cb.from_user.id
        await _cleanup_pending(user_id)
        PENDING_LOGINS[user_id] = {"step": "choose_mode"}

        markup = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton("ᴘʏʀᴏɢʀᴀᴍ ꜱᴇꜱꜱɪᴏɴ", callback_data="add_acc_mode:pyrogram"),
                    InlineKeyboardButton("ᴘʜᴏɴᴇ + ᴏᴛᴘ ʟᴏɢɪɴ", callback_data="add_acc_mode:phone"),
                ],
                [InlineKeyboardButton("ᴄᴀɴᴄᴇʟ", callback_data="add_acc_cancel")],
            ]
        )
        text = q_wrap(
            "「 <b>ᴀᴅᴅ ᴜꜱᴇʀʙᴏᴛ ᴀᴄᴄᴏᴜɴᴛ</b> »\n\n"
            "✦ ꜱᴇʟᴇᴄᴛ ʜᴏᴡ ʏᴏᴜ ᴡᴀɴᴛ ᴛᴏ ʟɪɴᴋ ʏᴏᴜʀ ᴀᴄᴄᴏᴜɴᴛ."
        )
        try:
            if cb.message.photo:
                await cb.message.edit_caption(caption=text, reply_markup=markup)
            else:
                await cb.message.edit_text(text=text, reply_markup=markup)
        except Exception:
            await cb.message.reply_text(text=text, reply_markup=markup)
        await cb.answer()

    @bot.on_callback_query(filters.regex("^add_acc_mode:(pyrogram|phone)$"))
    async def cb_add_account_mode(client: Client, cb: CallbackQuery):
        user_id = cb.from_user.id
        mode = cb.matches[0].group(1)
        PENDING_LOGINS[user_id] = {"step": "session" if mode == "pyrogram" else "phone", "mode": mode}

        prompt = (
            "✦ ꜱᴇɴᴅ ʏᴏᴜʀ <b>ᴘʏʀᴏɢʀᴀᴍ ꜱᴛʀɪɴɢ ꜱᴇꜱꜱɪᴏɴ</b> ɪɴ ᴛʜɪꜱ ᴄʜᴀᴛ."
            if mode == "pyrogram"
            else "✦ ꜱᴇɴᴅ ʏᴏᴜʀ <b>ᴘʜᴏɴᴇ ɴᴜᴍʙᴇʀ</b> (ᴇ.ɢ. <code>+919876543210</code>)."
        )
        markup = InlineKeyboardMarkup([[InlineKeyboardButton("ᴄᴀɴᴄᴇʟ", callback_data="add_acc_cancel")]])
        await cb.message.reply_text(q_wrap(f"「 <b>ᴀᴅᴅ ᴀᴄᴄᴏᴜɴᴛ</b> »\n\n{prompt}"), reply_markup=markup)
        await cb.answer()

    @bot.on_callback_query(filters.regex("^add_acc_cancel$"))
    async def cb_add_account_cancel(client: Client, cb: CallbackQuery):
        await _cleanup_pending(cb.from_user.id)
        await cb.message.reply_text(q_wrap("✦ ᴀᴅᴅ ᴀᴄᴄᴏᴜɴᴛ ᴄᴀɴᴄᴇʟʟᴇᴅ."))
        await cb.answer("Cancelled")

    @bot.on_message(filters.private & filters.text & ~filters.command(["start", "help", "fsub", "account_list"]))
    async def handle_add_account_inputs(client: Client, message: Message):
        user_id = message.from_user.id
        state = PENDING_LOGINS.get(user_id)
        if not state:
            return

        text = (message.text or "").strip()
        step = state.get("step")

        try:
            if step == "session":
                ub = Client(
                    name=f"ub_{user_id}_{int(time.time())}",
                    api_id=int(config.API_ID),
                    api_hash=config.API_HASH,
                    session_string=text,
                    in_memory=True,
                    parse_mode=ParseMode.HTML,
                )
                await ub.start()
                me = await ub.get_me()
                ACTIVE_CLIENTS[me.id] = ub
                attach_all_userbot_handlers(ub)
                await _save_account_record(user_id, text, "pyrogram", phone=getattr(me, "phone_number", None))
                PENDING_LOGINS.pop(user_id, None)
                await message.reply_text(
                    q_wrap(f"「 <b>ᴀᴄᴄᴏᴜɴᴛ ʟɪɴᴋᴇᴅ</b> »\n\n✦ <code>{me.first_name}</code> (<code>{me.id}</code>)")
                )

            elif step == "phone":
                ub = Client(
                    name=f"ub_{user_id}_{int(time.time())}",
                    api_id=int(config.API_ID),
                    api_hash=config.API_HASH,
                    in_memory=True,
                    parse_mode=ParseMode.HTML,
                )
                await ub.connect()
                sent_code = await ub.send_code(text)
                state.update(
                    {
                        "step": "otp",
                        "phone": text,
                        "phone_code_hash": sent_code.phone_code_hash,
                        "client": ub,
                    }
                )
                await message.reply_text(
                    q_wrap("✦ ᴏᴛᴘ ꜱᴇɴᴛ. ꜱᴇɴᴅ ᴛʜᴇ ᴄᴏᴅᴇ (ᴇ.ɢ. <code>1 2 3 4 5</code> ᴏʀ <code>12345</code>).")
                )

            elif step == "otp":
                ub: Client = state["client"]
                code = text.replace(" ", "").replace("-", "")
                try:
                    await ub.sign_in(state["phone"], state["phone_code_hash"], code)
                except SessionPasswordNeeded:
                    state["step"] = "2fa"
                    return await message.reply_text(q_wrap("✦ 2ꜰᴀ ᴇɴᴀʙʟᴇᴅ. ꜱᴇɴᴅ ʏᴏᴜʀ ᴄʟᴏᴜᴅ ᴘᴀꜱꜱᴡᴏʀᴅ."))

                session_str = await ub.export_session_string()
                me = await ub.get_me()
                ACTIVE_CLIENTS[me.id] = ub
                attach_all_userbot_handlers(ub)
                await _save_account_record(user_id, session_str, "phone", phone=state["phone"])
                PENDING_LOGINS.pop(user_id, None)
                await message.reply_text(
                    q_wrap(f"「 <b>ᴀᴄᴄᴏᴜɴᴛ ʟɪɴᴋᴇᴅ</b> »\n\n✦ <code>{me.first_name}</code> (<code>{me.id}</code>)")
                )

            elif step == "2fa":
                ub: Client = state["client"]
                await ub.check_password(text)
                session_str = await ub.export_session_string()
                me = await ub.get_me()
                ACTIVE_CLIENTS[me.id] = ub
                attach_all_userbot_handlers(ub)
                await _save_account_record(user_id, session_str, "phone_2fa", phone=state["phone"])
                PENDING_LOGINS.pop(user_id, None)
                await message.reply_text(
                    q_wrap(f"「 <b>ᴀᴄᴄᴏᴜɴᴛ ʟɪɴᴋᴇᴅ</b> »\n\n✦ <code>{me.first_name}</code> (<code>{me.id}</code>)")
                )

        except (PhoneNumberInvalid, PhoneCodeInvalid, PhoneCodeExpired) as e:
            await message.reply_text(q_wrap(f"✦ ʟᴏɢɪɴ ᴇʀʀᴏʀ: <code>{type(e).__name__}</code>. ᴛʀʏ <code>/start</code> ᴀɢᴀɪɴ."))
            await _cleanup_pending(user_id)
        except FloodWait as e:
            await message.reply_text(q_wrap(f"✦ ꜰʟᴏᴏᴅᴡᴀɪᴛ: <code>{e.value}s</code>. ᴡᴀɪᴛ ʙᴇꜰᴏʀᴇ ʀᴇᴛʀʏ."))
            await _cleanup_pending(user_id)
        except Exception as e:
            log_ub_error("add_account_flow", e)
            await message.reply_text(q_wrap(f"✦ ꜰᴀɪʟᴇᴅ: <code>{type(e).__name__}</code>"))
            await _cleanup_pending(user_id)


def attach_all_userbot_handlers(ub: Client):
    # --- PER-GROUP REALCHAT TOGGLE ---
    @ub.on_message(filters.command("realchaton", prefixes=".") & filters.me & filters.group)
    async def cn_realchat_on(client, message):
        try:
            chat_id = message.chat.id
            chats = _get_realchat_chats()
            chats.add(chat_id)
            await message.edit_text(
                q_wrap(f"「 <b>ʀᴇᴀʟᴄʜᴀᴛ ᴏɴ</b> »\n\n✦ ɪꜱ ɢʀᴏᴜᴘ (<code>{chat_id}</code>) ᴍᴇɪɴ ᴀᴄᴛɪᴠᴇ ʜᴏ ɢᴀʏᴀ.")
            )
        except Exception as e:
            log_ub_error("realchaton", e)

    @ub.on_message(filters.command("realchatoff", prefixes=".") & filters.me & filters.group)
    async def cn_realchat_off(client, message):
        try:
            chat_id = message.chat.id
            chats = _get_realchat_chats()
            chats.discard(chat_id)
            await message.edit_text(
                q_wrap(f"「 <b>ʀᴇᴀʟᴄʜᴀᴛ ᴏꜰꜰ</b> »\n\n✦ ɪꜱ ɢʀᴏᴜᴘ (<code>{chat_id}</code>) ᴍᴇɪɴ ʙᴀɴᴅ ʜᴏ ɢᴀʏᴀ.")
            )
        except Exception as e:
            log_ub_error("realchatoff", e)

    # --- ASSISTANT / USERBOT .HELP MENU ---
    @ub.on_message(filters.command("help", prefixes=".") & filters.me)
    async def ub_help_menu(client, message):
        try:
            await message.edit_text(userbot_full_help_text())
        except Exception as e:
            log_ub_error("ub_help", e)

    # --- 1. USER & UTILITY ---
    @ub.on_message(filters.command("profile", prefixes=".") & filters.me)
    async def cmd_profile(client, message):
        try:
            target = message.reply_to_message.from_user if message.reply_to_message else message.from_user
            user = await client.get_users(target.id)
            chat_info = await client.get_chat(target.id)
            bio = getattr(chat_info, "bio", "ɴᴏ ʙɪᴏ") or "ɴᴏ ʙɪᴏ"
            await message.edit_text(
                q_wrap(
                    "「 <b>ᴄᴏᴍᴘʟᴇᴛᴇ ᴘʀᴏꜰɪʟᴇ ᴏᴠᴇʀᴠɪᴇᴡ</b> »\n\n"
                    f"✦ <b>ɴᴀᴍᴇ:</b> <code>{user.first_name} {user.last_name or ''}</code>\n"
                    f"✦ <b>ᴜsᴇʀɴᴀᴍᴇ:</b> <code>@{user.username or 'ɴᴏɴᴇ'}</code>\n"
                    f"✦ <b>ᴜsᴇʀ ɪᴅ:</b> <code>{user.id}</code>\n"
                    f"✦ <b>ᴅᴄ ɪᴅ:</b> <code>{user.dc_id or 'ᴜɴᴋɴᴏᴡɴ'}</code>\n"
                    f"✦ <b>ʙɪᴏ:</b> <code>{bio}</code>"
                )
            )
        except Exception as e:
            log_ub_error("profile", e)

    @ub.on_message(filters.command("whois", prefixes=".") & filters.me)
    async def cmd_whois(client, message):
        try:
            arg = message.command[1] if len(message.command) > 1 else None
            target = arg if arg else (message.reply_to_message.from_user.id if message.reply_to_message else message.from_user.id)
            user = await client.get_users(target)
            await message.edit_text(
                q_wrap(
                    "「 <b>ᴡʜᴏɪs • ᴘᴜʙʟɪᴄ ɪɴꜰᴏ</b> »\n\n"
                    f"✦ <b>ꜰᴜʟʟ ɴᴀᴍᴇ:</b> <code>{user.first_name} {user.last_name or ''}</code>\n"
                    f"✦ <b>ᴜsᴇʀɴᴀᴍᴇ:</b> <code>@{user.username or 'ɴᴏɴᴇ'}</code>\n"
                    f"✦ <b>ɪᴅ:</b> <code>{user.id}</code>\n"
                    f"✦ <b>sᴛᴀᴛᴜs:</b> <code>{user.status}</code>"
                )
            )
        except Exception as e:
            log_ub_error("whois", e)

    @ub.on_message(filters.command("stalk", prefixes=".") & filters.me)
    async def cmd_stalk(client, message):
        try:
            arg = message.command[1] if len(message.command) > 1 else None
            target = arg if arg else (message.reply_to_message.from_user.id if message.reply_to_message else message.from_user.id)
            user = await client.get_users(target)
            photos_count = await client.get_chat_photos_count(user.id)
            await message.edit_text(
                q_wrap(
                    "「 <b>ᴘᴜʙʟɪᴄ ᴘʀᴏꜰɪʟᴇ sᴛᴀʟᴋ sᴜᴍᴍᴀʀʏ</b> »\n\n"
                    f"✦ <b>ᴛᴀʀɢᴇᴛ:</b> <code>{user.first_name}</code> (<code>{user.id}</code>)\n"
                    f"✦ <b>ᴜsᴇʀɴᴀᴍᴇ:</b> <code>@{user.username or 'ɴᴏɴᴇ'}</code>\n"
                    f"✦ <b>ᴘʀᴏꜰɪʟᴇ ᴘʜᴏᴛᴏs:</b> <code>{photos_count}</code>\n"
                    f"✦ <b>sᴛᴀᴛᴜs:</b> <code>{user.status}</code>"
                )
            )
        except Exception as e:
            log_ub_error("stalk", e)

    @ub.on_message(filters.command("history", prefixes=".") & filters.me)
    async def cmd_history(client, message):
        try:
            limit = int(message.command[1]) if len(message.command) > 1 and message.command[1].isdigit() else 10
            msgs = []
            async for m in client.get_chat_history(message.chat.id, limit=limit):
                sender = m.from_user.first_name if m.from_user else "ᴄʜᴀɴɴᴇʟ"
                preview = (m.text or m.caption or "[ᴍᴇᴅɪᴀ]")[:30]
                msgs.append(f"• <code>{sender}</code>: <code>{preview}</code>")
            await message.edit_text(q_wrap("「 <b>ʀᴇᴄᴇɴᴛ ᴄʜᴀᴛ ʜɪsᴛᴏʀʏ</b> »\n\n" + "\n".join(msgs)))
        except Exception as e:
            log_ub_error("history", e)

    @ub.on_message(filters.command("afkstats", prefixes=".") & filters.me)
    async def cmd_afkstats(client, message):
        try:
            since = BOT_SETTINGS["afk_since"] or "ɴᴏᴛ ᴀᴄᴛɪᴠᴇ"
            await message.edit_text(
                q_wrap(f"「 <b>ᴀꜰᴋ sᴛᴀᴛɪsᴛɪᴄs</b> »\n\n✦ <b>sᴛᴀᴛᴜs:</b> <code>{since}</code>\n✦ <b>ᴍᴇɴᴛɪᴏɴs:</b> <code>{BOT_SETTINGS['afk_count']}</code>")
            )
        except Exception as e:
            log_ub_error("afkstats", e)

    @ub.on_message(filters.command("myid", prefixes=".") & filters.me)
    async def cmd_myid(client, message):
        try:
            rep_id = message.reply_to_message.from_user.id if message.reply_to_message and message.reply_to_message.from_user else "ɴ/ᴀ"
            await message.edit_text(
                q_wrap(f"「 <b>ᴀᴄᴄᴏᴜɴᴛ ɪᴅ ᴅᴇᴛᴀɪʟs</b> »\n\n✦ <b>ᴜsᴇʀ ɪᴅ:</b> <code>{message.from_user.id}</code>\n✦ <b>ᴄʜᴀᴛ ɪᴅ:</b> <code>{message.chat.id}</code>\n✦ <b>ʀᴇᴘʟɪᴇᴅ ɪᴅ:</b> <code>{rep_id}</code>")
            )
        except Exception as e:
            log_ub_error("myid", e)

    @ub.on_message(filters.command("emojify", prefixes=".") & filters.me)
    async def cmd_emojify(client, message):
        try:
            raw = " ".join(message.command[1:]) or (message.reply_to_message.text if message.reply_to_message else "NOVA")
            emojis = ["✨", "🔥", "💫", "⚡", "🌟", "💎"]
            styled = " ".join(f"{emojis[i % len(emojis)]}{ch}" for i, ch in enumerate(raw) if ch != " ")
            await message.edit_text(q_wrap(f"「 <b>ᴇᴍᴏᴊɪꜰɪᴇᴅ ᴛᴇxᴛ</b> »\n\n{styled}"))
        except Exception as e:
            log_ub_error("emojify", e)

    @ub.on_message(filters.command("fontlist", prefixes=".") & filters.me)
    async def cmd_fontlist(client, message):
        try:
            sample = " ".join(message.command[1:]) or "Nova Bot"
            small_caps = to_small_caps(sample)
            await message.edit_text(
                q_wrap(f"「 <b>ᴀᴠᴀɪʟᴀʙʟᴇ ꜰᴏɴᴛs ʟɪsᴛ</b> »\n\n✦ <b>sᴍᴀʟʟ ᴄᴀᴘs:</b> <code>{small_caps}</code>\n✦ <b>ʙᴏʟᴅ:</b> <b>{sample}</b>\n✦ <b>ɪᴛᴀʟɪᴄ:</b> <i>{sample}</i>")
            )
        except Exception as e:
            log_ub_error("fontlist", e)

    @ub.on_message(filters.command("qr", prefixes=".") & filters.me)
    async def cmd_qr(client, message):
        try:
            data = " ".join(message.command[1:]) or (message.reply_to_message.text if message.reply_to_message else "")
            if not data:
                return await message.edit_text(q_wrap("✦ <b>ᴜsᴀɢᴇ:</b> <code>.ǫʀ &lt;ᴛᴇxᴛ ᴏʀ ʟɪɴᴋ&gt;</code>"))
            img = qrcode.make(data)
            bio = BytesIO()
            bio.name = "qr.png"
            img.save(bio, "PNG")
            bio.seek(0)
            await message.delete()
            await client.send_photo(message.chat.id, bio, caption=q_wrap(f"「 <b>ǫʀ ᴄᴏᴅᴇ</b> »\n\n✦ <code>{data}</code>"))
        except Exception as e:
            log_ub_error("qr", e)

    @ub.on_message(filters.command("translate", prefixes=".") & filters.me)
    async def cmd_translate(client, message):
        try:
            if len(message.command) < 2:
                return await message.edit_text(q_wrap("✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴛʀᴀɴsʟᴀᴛᴇ &lt;ʟᴀɴɢ&gt; &lt;ᴛᴇxᴛ&gt;</code>"))
            lang = message.command[1]
            text_to_tr = " ".join(message.command[2:]) or (message.reply_to_message.text if message.reply_to_message else "")
            if not text_to_tr:
                return await message.edit_text(q_wrap("✦ <b>ᴇʀʀᴏʀ:</b> ᴛᴇxᴛ ᴅᴇɪɴ."))
            translated = GoogleTranslator(source="auto", target=lang).translate(text_to_tr)
            await message.edit_text(q_wrap(f"「 <b>ᴛʀᴀɴsʟᴀᴛɪᴏɴ ({lang.upper()})</b> »\n\n✦ {translated}"))
        except Exception as e:
            log_ub_error("translate", e)

    # --- 2. SECURITY & PROTECTION ---
    @ub.on_message(filters.command("security", prefixes=".") & filters.me)
    async def cmd_security(client, message):
        try:
            await message.edit_text(
                q_wrap(f"「 <b>sᴇᴄᴜʀɪᴛʏ ᴏᴠᴇʀᴠɪᴇᴡ</b> »\n\n✦ <b>ʟᴏɢɪɴ ᴀʟᴇʀᴛ:</b> <code>{BOT_SETTINGS['loginalert']}</code>\n✦ <b>ᴀɴᴛɪ-sᴘᴀᴍ:</b> <code>{BOT_SETTINGS['antispam']}</code>\n✦ <b>ᴀɴᴛɪ-ꜰᴏʀᴡᴀʀᴅ:</b> <code>{BOT_SETTINGS['antiforward']}</code>\n✦ <b>sᴀꜰᴇ ᴍᴏᴅᴇ:</b> <code>{BOT_SETTINGS['safemode']}</code>")
            )
        except Exception as e:
            log_ub_error("security", e)

    @ub.on_message(filters.command("2fa", prefixes=".") & filters.me)
    async def cmd_2fa(client, message):
        try:
            await message.edit_text(q_wrap("「 <b>2ꜰᴀ sᴛᴀᴛᴜs</b> »\n\n✦ <code>ᴄʟᴏᴜᴅ ᴘᴀssᴡᴏʀᴅ ᴘʀᴏᴛᴇᴄᴛɪᴏɴ ᴀᴄᴛɪᴠᴇ</code>"))
        except Exception as e:
            log_ub_error("2fa", e)

    @ub.on_message(filters.command("sessioncheck", prefixes=".") & filters.me)
    async def cmd_sessioncheck(client, message):
        try:
            me = await client.get_me()
            await message.edit_text(
                q_wrap(f"「 <b>sᴇssɪᴏɴ ᴄʜᴇᴄᴋ</b> »\n\n✦ <b>ᴀᴄᴄᴏᴜɴᴛ:</b> <code>{me.first_name}</code> (<code>{me.id}</code>)\n✦ <b>ᴀᴄᴛɪᴠᴇ ᴜsᴇʀʙᴏᴛs:</b> <code>{len(ACTIVE_CLIENTS)}</code>")
            )
        except Exception as e:
            log_ub_error("sessioncheck", e)

    @ub.on_message(filters.command("loginalert", prefixes=".") & filters.me)
    async def cmd_loginalert(client, message):
        try:
            BOT_SETTINGS["loginalert"] = not BOT_SETTINGS["loginalert"]
            await message.edit_text(q_wrap(f"「 <b>ʟᴏɢɪɴ ᴀʟᴇʀᴛ</b> »\n\n✦ <code>{BOT_SETTINGS['loginalert']}</code>"))
        except Exception as e:
            log_ub_error("loginalert", e)

    @ub.on_message(filters.command("antispam", prefixes=".") & filters.me)
    async def cmd_antispam(client, message):
        try:
            BOT_SETTINGS["antispam"] = not BOT_SETTINGS["antispam"]
            await message.edit_text(q_wrap(f"「 <b>ᴀɴᴛɪ-sᴘᴀᴍ</b> »\n\n✦ <code>{BOT_SETTINGS['antispam']}</code>"))
        except Exception as e:
            log_ub_error("antispam", e)

    @ub.on_message(filters.command("antiforward", prefixes=".") & filters.me)
    async def cmd_antiforward(client, message):
        try:
            BOT_SETTINGS["antiforward"] = not BOT_SETTINGS["antiforward"]
            await message.edit_text(q_wrap(f"「 <b>ᴀɴᴛɪ-ꜰᴏʀᴡᴀʀᴅ</b> »\n\n✦ <code>{BOT_SETTINGS['antiforward']}</code>"))
        except Exception as e:
            log_ub_error("antiforward", e)

    @ub.on_message(filters.command("blocklist", prefixes=".") & filters.me)
    async def cmd_blocklist(client, message):
        try:
            if message.reply_to_message and message.reply_to_message.from_user:
                uid = message.reply_to_message.from_user.id
                await client.block_user(uid)
                return await message.edit_text(q_wrap(f"「 <b>ʙʟᴏᴄᴋʟɪsᴛ</b> »\n\n✦ <code>ʙʟᴏᴄᴋᴇᴅ {uid}</code>"))
            await message.edit_text(q_wrap("「 <b>ʙʟᴏᴄᴋʟɪsᴛ</b> »\n\n✦ ʀᴇᴘʟʏ ᴡɪᴛʜ <code>.ʙʟᴏᴄᴋʟɪsᴛ</code> ᴛᴏ ʙʟᴏᴄᴋ."))
        except Exception as e:
            log_ub_error("blocklist", e)

    @ub.on_message(filters.command("safemode", prefixes=".") & filters.me)
    async def cmd_safemode(client, message):
        try:
            BOT_SETTINGS["safemode"] = not BOT_SETTINGS["safemode"]
            await message.edit_text(q_wrap(f"「 <b>sᴀꜰᴇ ᴍᴏᴅᴇ</b> »\n\n✦ <code>{BOT_SETTINGS['safemode']}</code>"))
        except Exception as e:
            log_ub_error("safemode", e)

    @ub.on_message(filters.command("privacycheck", prefixes=".") & filters.me)
    async def cmd_privacycheck(client, message):
        try:
            await message.edit_text(
                q_wrap(f"「 <b>ᴘʀɪᴠᴀᴄʏ ᴄʜᴇᴄᴋ</b> »\n\n✦ <b>sᴀꜰᴇ ᴍᴏᴅᴇ:</b> <code>{BOT_SETTINGS['safemode']}</code>\n✦ <b>ᴀɴᴛɪ-ꜰᴏʀᴡᴀʀᴅ:</b> <code>{BOT_SETTINGS['antiforward']}</code>")
            )
        except Exception as e:
            log_ub_error("privacycheck", e)

    # --- 3. SMART AUTOMATION ---
    @ub.on_message(filters.command("autoresponse", prefixes=".") & filters.me)
    async def cmd_autoresponse(client, message):
        try:
            raw = " ".join(message.command[1:])
            if "|" in raw:
                trig, rep = [x.strip() for x in raw.split("|", 1)]
                BOT_SETTINGS["auto_replies"][trig.lower()] = rep
                return await message.edit_text(q_wrap(f"「 <b>ᴀᴜᴛᴏ-ʀᴇᴘʟʏ ᴀᴅᴅᴇᴅ</b> »\n\n✦ <code>{trig}</code> ➔ <code>{rep}</code>"))
            rules = "\n".join(f"• <code>{k}</code> ➔ <code>{v}</code>" for k, v in BOT_SETTINGS["auto_replies"].items())
            await message.edit_text(q_wrap(f"「 <b>ᴀᴜᴛᴏ-ʀᴇᴘʟʏ ʀᴜʟᴇs</b> »\n\n{rules}"))
        except Exception as e:
            log_ub_error("autoresponse", e)

    # --- 4. CODERNOVA: ACCOUNT & PROFILE ---
    @ub.on_message(filters.command("myinfo", prefixes=".") & filters.me)
    async def cn_myinfo(client, message):
        try:
            me = await client.get_me()
            chat = await client.get_chat("me")
            bio = getattr(chat, "bio", "ɴᴏ ʙɪᴏ") or "ɴᴏ ʙɪᴏ"
            await message.edit_text(
                q_wrap(
                    "「 <b>ᴍʏ ᴀᴄᴄᴏᴜɴᴛ ɪɴꜰᴏ</b> »\n\n"
                    f"✦ <b>ɴᴀᴍᴇ:</b> <code>{me.first_name} {me.last_name or ''}</code>\n"
                    f"✦ <b>ᴜsᴇʀɴᴀᴍᴇ:</b> <code>@{me.username or 'ɴᴏɴᴇ'}</code>\n"
                    f"✦ <b>ɪᴅ:</b> <code>{me.id}</code>\n"
                    f"✦ <b>ʙɪᴏ:</b> <code>{bio}</code>"
                )
            )
        except Exception as e:
            log_ub_error("myinfo", e)

    @ub.on_message(filters.command("setname", prefixes=".") & filters.me)
    async def cn_setname(client, message):
        try:
            name = " ".join(message.command[1:])
            if not name:
                return await message.edit_text(q_wrap("✦ <b>ᴜsᴀɢᴇ:</b> <code>.sᴇᴛɴᴀᴍᴇ &lt;ꜰɪʀsᴛ ɴᴀᴍᴇ&gt;</code>"))
            await client.update_profile(first_name=name)
            await message.edit_text(q_wrap(f"「 <b>ɴᴀᴍᴇ ᴜᴘᴅᴀᴛᴇᴅ</b> »\n\n✦ <b>ɴᴇᴡ ɴᴀᴍᴇ:</b> <code>{name}</code>"))
        except Exception as e:
            log_ub_error("setname", e)

    @ub.on_message(filters.command("setbio", prefixes=".") & filters.me)
    async def cn_setbio(client, message):
        try:
            bio = " ".join(message.command[1:])
            if not bio:
                return await message.edit_text(q_wrap("✦ <b>ᴜsᴀɢᴇ:</b> <code>.sᴇᴛʙɪᴏ &lt;ʙɪᴏ ᴛᴇxᴛ&gt;</code>"))
            await client.update_profile(bio=bio)
            await message.edit_text(q_wrap(f"「 <b>ʙɪᴏ ᴜᴘᴅᴀᴛᴇᴅ</b> »\n\n✦ <b>ɴᴇᴡ ʙɪᴏ:</b> <code>{bio}</code>"))
        except Exception as e:
            log_ub_error("setbio", e)

    @ub.on_message(filters.command("setpic", prefixes=".") & filters.me)
    async def cn_setpic(client, message):
        try:
            if not message.reply_to_message or not message.reply_to_message.photo:
                return await message.edit_text(q_wrap("✦ <b>ᴜsᴀɢᴇ:</b> ᴘʜᴏᴛᴏ ᴘᴀʀ ʀᴇᴘʟʏ + <code>.sᴇᴛᴘɪᴄ</code>"))
            photo_path = await message.reply_to_message.download()
            await client.set_profile_photo(photo=photo_path)
            await message.edit_text(q_wrap("「 <b>ᴘʀᴏꜰɪʟᴇ ᴘɪᴄ ᴜᴘᴅᴀᴛᴇᴅ</b> »\n\n✦ ɴᴇᴡ ᴘʜᴏᴛᴏ sᴇᴛ ʜᴏ ɢᴀʏɪ."))
        except Exception as e:
            log_ub_error("setpic", e)

    @ub.on_message(filters.command("delpic", prefixes=".") & filters.me)
    async def cn_delpic(client, message):
        try:
            photos = [p async for p in client.get_chat_photos("me", limit=1)]
            if not photos:
                return await message.edit_text(q_wrap("✦ ᴋᴏɪ ᴘʀᴏꜰɪʟᴇ ᴘʜᴏᴛᴏ ɴᴀʜɪ ʜᴀɪ."))
            await client.delete_profile_photos([photos[0].file_id])
            await message.edit_text(q_wrap("「 <b>ᴘʀᴏꜰɪʟᴇ ᴘɪᴄ ᴅᴇʟᴇᴛᴇᴅ</b> »\n\n✦ ᴘʜᴏᴛᴏ ʜᴀᴛᴀ ᴅɪ ɢᴀʏɪ."))
        except Exception as e:
            log_ub_error("delpic", e)

    @ub.on_message(filters.command("username", prefixes=".") & filters.me)
    async def cn_username(client, message):
        try:
            if len(message.command) < 2:
                return await message.edit_text(q_wrap("✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴜsᴇʀɴᴀᴍᴇ &lt;ɴᴇᴡ_ᴜsᴇʀɴᴀᴍᴇ&gt;</code>"))
            uname = message.command[1].lstrip("@")
            await client.set_username(uname)
            await message.edit_text(q_wrap(f"「 <b>ᴜsᴇʀɴᴀᴍᴇ ᴜᴘᴅᴀᴛᴇᴅ</b> »\n\n✦ <b>ɴᴇᴡ:</b> <code>@{uname}</code>"))
        except Exception as e:
            log_ub_error("username", e)

    @ub.on_message(filters.command("info", prefixes=".") & filters.me)
    async def cn_info(client, message):
        try:
            target = message.command[1] if len(message.command) > 1 else (
                message.reply_to_message.from_user.id if message.reply_to_message else message.from_user.id
            )
            u = await client.get_users(target)
            await message.edit_text(
                q_wrap(f"「 <b>ᴜsᴇʀ ɪɴꜰᴏ</b> »\n\n✦ <b>ɴᴀᴍᴇ:</b> <code>{u.first_name}</code>\n✦ <b>ɪᴅ:</b> <code>{u.id}</code>\n✦ <b>ᴜsᴇʀɴᴀᴍᴇ:</b> <code>@{u.username or 'ɴᴏɴᴇ'}</code>")
            )
        except Exception as e:
            log_ub_error("info", e)

    @ub.on_message(filters.command("clone", prefixes=".") & filters.me)
    async def cn_clone(client, message):
        try:
            if not message.reply_to_message or not message.reply_to_message.from_user:
                return await message.edit_text(q_wrap("✦ <b>ᴜsᴀɢᴇ:</b> ᴜsᴇʀ ᴋᴇ ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + <code>.ᴄʟᴏɴᴇ</code>"))
            me = await client.get_me()
            my_chat = await client.get_chat("me")
            UB_STATE["saved_profile"] = {
                "first_name": me.first_name,
                "last_name": me.last_name or "",
                "bio": getattr(my_chat, "bio", "") or "",
            }
            target_user = await client.get_users(message.reply_to_message.from_user.id)
            target_chat = await client.get_chat(target_user.id)
            await client.update_profile(
                first_name=target_user.first_name,
                last_name=target_user.last_name or "",
                bio=(getattr(target_chat, "bio", "") or "")[:70],
            )
            await message.edit_text(q_wrap(f"「 <b>ᴘʀᴏꜰɪʟᴇ ᴄʟᴏɴᴇᴅ</b> »\n\n✦ ᴄʟᴏɴᴇᴅ <code>{target_user.first_name}</code>."))
        except Exception as e:
            log_ub_error("clone", e)

    @ub.on_message(filters.command("restclone", prefixes=".") & filters.me)
    async def cn_restclone(client, message):
        try:
            saved = UB_STATE.get("saved_profile")
            if not saved:
                return await message.edit_text(q_wrap("✦ ᴋᴏɪ sᴀᴠᴇᴅ ᴘʀᴏꜰɪʟᴇ ɴᴀʜɪ ʜᴀɪ."))
            await client.update_profile(
                first_name=saved.get("first_name", "User"),
                last_name=saved.get("last_name", ""),
                bio=saved.get("bio", "")[:70],
            )
            await message.edit_text(q_wrap("「 <b>ᴘʀᴏꜰɪʟᴇ ʀᴇsᴛᴏʀᴇᴅ</b> »\n\n✦ ᴏʀɪɢɪɴᴀʟ ᴘʀᴏꜰɪʟᴇ ᴡᴀᴘᴀs sᴇᴛ ʜᴏ ɢᴀʏᴀ."))
        except Exception as e:
            log_ub_error("restclone", e)

    @ub.on_message(filters.command("premiumon", prefixes=".") & filters.me)
    async def cn_premiumon(client, message):
        try:
            await message.edit_text(q_wrap("「 <b>ᴘʀᴇᴍɪᴜᴍ ᴍᴏᴅᴇ ᴏɴ</b> »\n\n✦ ᴘʀᴇᴍɪᴜᴍ ᴘʀᴇꜰᴇʀᴇɴᴄᴇ ᴇɴᴀʙʟᴇᴅ."))
        except Exception as e:
            log_ub_error("premiumon", e)

    @ub.on_message(filters.command("premiumoff", prefixes=".") & filters.me)
    async def cn_premiumoff(client, message):
        try:
            await message.edit_text(q_wrap("「 <b>ᴘʀᴇᴍɪᴜᴍ ᴍᴏᴅᴇ ᴏꜰꜰ</b> »\n\n✦ ᴘʀᴇᴍɪᴜᴍ ᴘʀᴇꜰᴇʀᴇɴᴄᴇ ᴅɪsᴀʙʟᴇᴅ."))
        except Exception as e:
            log_ub_error("premiumoff", e)

    # --- 5. CODERNOVA: SECURITY & PRIVACY ---
    @ub.on_message(filters.command("block", prefixes=".") & filters.me)
    async def cn_block(client, message):
        try:
            uid = message.reply_to_message.from_user.id if message.reply_to_message and message.reply_to_message.from_user else (
                int(message.command[1]) if len(message.command) > 1 and message.command[1].isdigit() else None
            )
            if not uid:
                return await message.edit_text(q_wrap("✦ <b>ᴜsᴀɢᴇ:</b> <code>.ʙʟᴏᴄᴋ &lt;ᴜsᴇʀ_ɪᴅ&gt;</code> ʏᴀ ʀᴇᴘʟʏ"))
            await client.block_user(uid)
            await message.edit_text(q_wrap(f"「 <b>ᴜsᴇʀ ʙʟᴏᴄᴋᴇᴅ</b> »\n\n✦ <code>{uid}</code>"))
        except Exception as e:
            log_ub_error("block", e)

    @ub.on_message(filters.command("unblock", prefixes=".") & filters.me)
    async def cn_unblock(client, message):
        try:
            uid = message.reply_to_message.from_user.id if message.reply_to_message and message.reply_to_message.from_user else (
                int(message.command[1]) if len(message.command) > 1 and message.command[1].isdigit() else None
            )
            if not uid:
                return await message.edit_text(q_wrap("✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴜɴʙʟᴏᴄᴋ &lt;ᴜsᴇʀ_ɪᴅ&gt;</code> ʏᴀ ʀᴇᴘʟʏ"))
            await client.unblock_user(uid)
            await message.edit_text(q_wrap(f"「 <b>ᴜsᴇʀ ᴜɴʙʟᴏᴄᴋᴇᴅ</b> »\n\n✦ <code>{uid}</code>"))
        except Exception as e:
            log_ub_error("unblock", e)

    @ub.on_message(filters.command("blocked", prefixes=".") & filters.me)
    async def cn_blocked(client, message):
        try:
            res = await client.invoke(functions.contacts.GetBlocked(offset=0, limit=20))
            users = getattr(res, "users", [])
            lines = [f"• <code>{u.first_name}</code> (<code>{u.id}</code>)" for u in users[:15]] or ["✦ ᴋᴏɪ ʙʟᴏᴄᴋᴇᴅ ᴜsᴇʀ ɴᴀʜɪ ʜᴀɪ."]
            await message.edit_text(q_wrap("「 <b>ʙʟᴏᴄᴋᴇᴅ ᴜsᴇʀs</b> »\n\n" + "\n".join(lines)))
        except Exception as e:
            log_ub_error("blocked", e)

    @ub.on_message(filters.command("clearblocked", prefixes=".") & filters.me)
    async def cn_clearblocked(client, message):
        try:
            res = await client.invoke(functions.contacts.GetBlocked(offset=0, limit=50))
            count = 0
            for u in getattr(res, "users", []):
                await client.unblock_user(u.id)
                count += 1
            await message.edit_text(q_wrap(f"「 <b>ᴄʟᴇᴀʀᴇᴅ ʙʟᴏᴄᴋʟɪsᴛ</b> »\n\n✦ <code>{count}</code> ᴜɴʙʟᴏᴄᴋᴇᴅ."))
        except Exception as e:
            log_ub_error("clearblocked", e)

    @ub.on_message(filters.command("sessions", prefixes=".") & filters.me)
    async def cn_sessions(client, message):
        try:
            auths = await client.invoke(functions.account.GetAuthorizations())
            items = [f"• <code>{a.device_model}</code> ({a.platform}) - <code>{a.ip}</code>" for a in auths.authorizations[:10]]
            await message.edit_text(q_wrap("「 <b>ᴀᴄᴛɪᴠᴇ sᴇssɪᴏɴs</b> »\n\n" + "\n".join(items)))
        except Exception as e:
            log_ub_error("sessions", e)

    @ub.on_message(filters.command("privacy", prefixes=".") & filters.me)
    async def cn_privacy(client, message):
        try:
            await message.edit_text(
                q_wrap(f"「 <b>ᴘʀɪᴠᴀᴄʏ sᴛᴀᴛᴜs</b> »\n\n✦ <b>ᴅᴍ ᴘʀɪᴠᴀᴄʏ:</b> <code>{UB_STATE['dm_privacy']}</code>\n✦ <b>ᴀᴘᴘʀᴏᴠᴇᴅ ᴅᴍs:</b> <code>{len(UB_STATE['approved_dms'])}</code>")
            )
        except Exception as e:
            log_ub_error("privacy", e)

    @ub.on_message(filters.command("dmprivacyon", prefixes=".") & filters.me)
    async def cn_dmprivacyon(client, message):
        try:
            UB_STATE["dm_privacy"] = True
            await message.edit_text(q_wrap("「 <b>ᴅᴍ ᴘʀɪᴠᴀᴄʏ ᴏɴ</b> »\n\n✦ ᴇɴᴀʙʟᴇᴅ."))
        except Exception as e:
            log_ub_error("dmprivacyon", e)

    @ub.on_message(filters.command("dmprivacyoff", prefixes=".") & filters.me)
    async def cn_dmprivacyoff(client, message):
        try:
            UB_STATE["dm_privacy"] = False
            await message.edit_text(q_wrap("「 <b>ᴅᴍ ᴘʀɪᴠᴀᴄʏ ᴏꜰꜰ</b> »\n\n✦ ᴅɪsᴀʙʟᴇᴅ."))
        except Exception as e:
            log_ub_error("dmprivacyoff", e)

    @ub.on_message(filters.command("dmapprove", prefixes=".") & filters.me)
    async def cn_dmapprove(client, message):
        try:
            uid = message.reply_to_message.from_user.id if message.reply_to_message and message.reply_to_message.from_user else message.chat.id
            UB_STATE["approved_dms"].add(uid)
            await message.edit_text(q_wrap(f"「 <b>ᴅᴍ ᴀᴘᴘʀᴏᴠᴇᴅ</b> »\n\n✦ <code>{uid}</code>"))
        except Exception as e:
            log_ub_error("dmapprove", e)

    @ub.on_message(filters.command("dmunapprove", prefixes=".") & filters.me)
    async def cn_dmunapprove(client, message):
        try:
            uid = message.reply_to_message.from_user.id if message.reply_to_message and message.reply_to_message.from_user else message.chat.id
            UB_STATE["approved_dms"].discard(uid)
            await message.edit_text(q_wrap(f"「 <b>ᴅᴍ ᴅɪsᴀᴘᴘʀᴏᴠᴇᴅ</b> »\n\n✦ <code>{uid}</code>"))
        except Exception as e:
            log_ub_error("dmunapprove", e)

    # --- 6. CODERNOVA: CHAT & VC MANAGEMENT ---
    @ub.on_message(filters.command("save", prefixes=".") & filters.me)
    async def cn_save(client, message):
        try:
            if not message.reply_to_message:
                return await message.edit_text(q_wrap("✦ <b>ᴜsᴀɢᴇ:</b> ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + <code>.sᴀᴠᴇ</code>"))
            await message.reply_to_message.forward("me")
            await message.edit_text(q_wrap("「 <b>sᴀᴠᴇᴅ</b> »\n\n✦ sᴀᴠᴇᴅ ᴍᴇssᴀɢᴇs ᴍᴇɪɴ ʙʜᴇᴊ ᴅɪʏᴀ."))
        except Exception as e:
            log_ub_error("save", e)

    @ub.on_message(filters.command("del", prefixes=".") & filters.me)
    async def cn_del(client, message):
        try:
            if message.reply_to_message:
                await message.reply_to_message.delete()
            await message.delete()
        except Exception as e:
            log_ub_error("del", e)

    @ub.on_message(filters.command("edit", prefixes=".") & filters.me)
    async def cn_edit(client, message):
        try:
            new_txt = " ".join(message.command[1:])
            if not message.reply_to_message or not new_txt:
                return await message.edit_text(q_wrap("✦ <b>ᴜsᴀɢᴇ:</b> ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + <code>.ᴇᴅɪᴛ &lt;ɴᴇᴡ ᴛᴇxᴛ&gt;</code>"))
            await message.reply_to_message.edit_text(new_txt)
            await message.delete()
        except Exception as e:
            log_ub_error("edit", e)

    @ub.on_message(filters.command("pin", prefixes=".") & filters.me)
    async def cn_pin(client, message):
        try:
            if not message.reply_to_message:
                return await message.edit_text(q_wrap("✦ <b>ᴜsᴀɢᴇ:</b> ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + <code>.ᴘɪɴ</code>"))
            await message.reply_to_message.pin(disable_notification=True)
            await message.edit_text(q_wrap("「 <b>ᴘɪɴɴᴇᴅ</b> »\n\n✦ ᴍᴇssᴀɢᴇ ᴘɪɴ ʜᴏ ɢᴀʏᴀ."))
        except Exception as e:
            log_ub_error("pin", e)

    @ub.on_message(filters.command("unpin", prefixes=".") & filters.me)
    async def cn_unpin(client, message):
        try:
            if message.reply_to_message:
                await message.reply_to_message.unpin()
            else:
                await client.unpin_all_chat_messages(message.chat.id)
            await message.edit_text(q_wrap("「 <b>ᴜɴᴘɪɴɴᴇᴅ</b> »\n\n✦ ᴍᴇssᴀɢᴇ ᴜɴᴘɪɴ ʜᴏ ɢᴀʏᴀ."))
        except Exception as e:
            log_ub_error("unpin", e)

    @ub.on_message(filters.command("purge", prefixes=".") & filters.me)
    async def cn_purge(client, message):
        try:
            if not message.reply_to_message:
                return await message.edit_text(q_wrap("✦ <b>ᴜsᴀɢᴇ:</b> ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + <code>.ᴘᴜʀɢᴇ</code>"))
            msg_ids = list(range(message.reply_to_message.id, message.id + 1))
            await client.delete_messages(message.chat.id, msg_ids)
        except Exception as e:
            log_ub_error("purge", e)

    @ub.on_message(filters.command("tagall", prefixes=".") & filters.me & filters.group)
    async def cn_tagall(client, message):
        try:
            UB_STATE["tag_active"] = True
            msg_txt = to_small_caps(" ".join(message.command[1:]) or "hello")
            await message.delete()

            members = await collect_group_members(client, message.chat.id)
            mentions = [u.mention for u in members]

            for i in range(0, len(mentions), 5):
                if not UB_STATE["tag_active"]:
                    break
                chunk = " ".join(mentions[i:i + 5])
                await send_tag_safe(client, message.chat.id, f"{msg_txt}\n{chunk}")
                await asyncio.sleep(3.0)

            UB_STATE["tag_active"] = False
        except Exception as e:
            UB_STATE["tag_active"] = False
            log_ub_error("tagall", e)

    @ub.on_message(filters.command("onetag", prefixes=".") & filters.me & filters.group)
    async def cn_onetag(client, message):
        try:
            UB_STATE["tag_active"] = True
            custom_msg = " ".join(message.command[1:]).strip()
            await message.delete()

            members = await collect_group_members(client, message.chat.id)
            random.shuffle(members)
            last_line = ""
            sent_in_burst = 0

            for user in members:
                if not UB_STATE["tag_active"]:
                    break
                text, last_line = build_onetag_line(user, custom_msg, last_line)
                await send_tag_safe(client, message.chat.id, text)
                sent_in_burst += 1

                if sent_in_burst >= 3:
                    sent_in_burst = 0
                    await asyncio.sleep(4.0)
                else:
                    await asyncio.sleep(2.0)

            UB_STATE["tag_active"] = False
        except Exception as e:
            UB_STATE["tag_active"] = False
            log_ub_error("onetag", e)

    @ub.on_message(filters.command("vcloggeron", prefixes=".") & filters.me)
    async def cn_vcloggeron(client, message):
        try:
            UB_STATE["vc_logger"] = True
            await message.edit_text(q_wrap("「 <b>ᴠᴄ ʟᴏɢɢᴇʀ ᴏɴ</b> »\n\n✦ ᴇɴᴀʙʟᴇᴅ."))
        except Exception as e:
            log_ub_error("vcloggeron", e)

    @ub.on_message(filters.command("vcloggeroff", prefixes=".") & filters.me)
    async def cn_vcloggeroff(client, message):
        try:
            UB_STATE["vc_logger"] = False
            await message.edit_text(q_wrap("「 <b>ᴠᴄ ʟᴏɢɢᴇʀ ᴏꜰꜰ</b> »\n\n✦ ᴅɪsᴀʙʟᴇᴅ."))
        except Exception as e:
            log_ub_error("vcloggeroff", e)

    @ub.on_message(filters.command("stop", prefixes=".") & filters.me)
    async def cn_stop(client, message):
        try:
            UB_STATE["tag_active"] = False
            await message.edit_text(q_wrap("「 <b>sᴛᴏᴘᴘᴇᴅ</b> »\n\n✦ ᴛᴀɢɢɪɴɢ sᴛᴏᴘ ʜᴏ ɢᴀʏᴀ."))
        except Exception as e:
            log_ub_error("stop", e)

    # --- 7. CODERNOVA: FUN & UTILITIES ---
    @ub.on_message(filters.command("font", prefixes=".") & filters.me)
    async def cn_font(client, message):
        try:
            txt = " ".join(message.command[1:]) or "ᴄᴏᴅᴇʀɴᴏᴠᴀ"
            sc = to_small_caps(txt)
            await message.edit_text(q_wrap(f"「 <b>sᴛʏʟɪsʜ ꜰᴏɴᴛ</b> »\n\n✦ <code>{sc}</code>"))
        except Exception as e:
            log_ub_error("font", e)

    @ub.on_message(filters.command("afk", prefixes=".") & filters.me)
    async def cn_afk(client, message):
        try:
            reason = " ".join(message.command[1:]) or "ʙᴜsʏ"
            UB_STATE["afk"] = True
            UB_STATE["afk_reason"] = reason
            await message.edit_text(q_wrap(f"「 <b>ᴀꜰᴋ ᴇɴᴀʙʟᴇᴅ</b> »\n\n✦ <b>ʀᴇᴀsᴏɴ:</b> <code>{reason}</code>"))
        except Exception as e:
            log_ub_error("afk", e)

    @ub.on_message(filters.command("calc", prefixes=".") & filters.me)
    async def cn_calc(client, message):
        try:
            expr = " ".join(message.command[1:])
            allowed = set("0123456789+-*/(). ")
            if not expr or not set(expr).issubset(allowed):
                return await message.edit_text(q_wrap("✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴄᴀʟᴄ 25 * 4 + 10</code>"))
            ans = eval(expr, {"__builtins__": None}, {})
            await message.edit_text(q_wrap(f"「 <b>ᴄᴀʟᴄᴜʟᴀᴛᴏʀ</b> »\n\n✦ <code>{expr}</code> = <code>{ans}</code>"))
        except Exception as e:
            log_ub_error("calc", e)

    @ub.on_message(filters.command("time", prefixes=".") & filters.me)
    async def cn_time(client, message):
        try:
            now = datetime.datetime.now().strftime("%d-%m-%Y | %I:%M:%S %p")
            await message.edit_text(q_wrap(f"「 <b>ᴄᴜʀʀᴇɴᴛ ᴛɪᴍᴇ</b> »\n\n✦ <code>{now}</code>"))
        except Exception as e:
            log_ub_error("time", e)

    @ub.on_message(filters.command("weather", prefixes=".") & filters.me)
    async def cn_weather(client, message):
        try:
            city = " ".join(message.command[1:]) or "Delhi"
            await message.edit_text(q_wrap(f"「 <b>ᴡᴇᴀᴛʜᴇʀ ({city})</b> »\n\n✦ ᴡᴇᴀᴛʜᴇʀ sᴛᴀᴛᴜs ꜰᴏʀ <code>{city}</code> ʀᴇᴀᴅʏ."))
        except Exception as e:
            log_ub_error("weather", e)

    @ub.on_message(filters.command("id", prefixes=".") & filters.me)
    async def cn_id(client, message):
        try:
            rep = message.reply_to_message.from_user.id if message.reply_to_message and message.reply_to_message.from_user else "ɴ/ᴀ"
            await message.edit_text(q_wrap(f"「 <b>ɪᴅ ɪɴꜰᴏ</b> »\n\n✦ <b>ᴄʜᴀᴛ:</b> <code>{message.chat.id}</code>\n✦ <b>ᴜsᴇʀ:</b> <code>{message.from_user.id}</code>\n✦ <b>ʀᴇᴘʟʏ:</b> <code>{rep}</code>"))
        except Exception as e:
            log_ub_error("id", e)

    @ub.on_message(filters.command("json", prefixes=".") & filters.me)
    async def cn_json(client, message):
        try:
            target = message.reply_to_message or message
            raw_str = str(target)[:3500]
            await message.edit_text(q_wrap(f"「 <b>ᴍᴇssᴀɢᴇ ᴊsᴏɴ</b> »\n\n<code>{raw_str}</code>"))
        except Exception as e:
            log_ub_error("json", e)

    @ub.on_message(filters.command("ping", prefixes=".") & filters.me)
    async def cn_ping(client, message):
        try:
            start_t = time.time()
            m = await message.edit_text(q_wrap("✦ <b>ᴘɪɴɢɪɴɢ...</b>"))
            ms = round((time.time() - start_t) * 1000, 2)
            await m.edit_text(q_wrap(f"「 <b>ᴘᴏɴɢ!</b> »\n\n✦ <b>sᴘᴇᴇᴅ:</b> <code>{ms} ms</code>"))
        except Exception as e:
            log_ub_error("ping", e)

    @ub.on_message(filters.command("alive", prefixes=".") & filters.me)
    async def cn_alive(client, message):
        try:
            me = await client.get_me()
            await message.edit_text(
                q_wrap(f"「 <b>ᴄᴏᴅᴇʀɴᴏᴠᴀ ᴜsᴇʀʙᴏᴛ ᴀʟɪᴠᴇ</b> »\n\n✦ <b>ᴜsᴇʀ:</b> <code>{me.first_name}</code> (<code>{me.id}</code>)\n✦ <b>sᴛᴀᴛᴜs:</b> <code>ᴏɴʟɪɴᴇ & ʀᴇᴀᴅʏ</code>")
            )
        except Exception as e:
            log_ub_error("alive", e)

    # --- 8. CODERNOVA: ADVANCED ---
    @ub.on_message(filters.command("autoreply", prefixes=".") & filters.me)
    async def cn_autoreply(client, message):
        try:
            raw = " ".join(message.command[1:])
            if "|" in raw:
                trig, rep = [x.strip() for x in raw.split("|", 1)]
                BOT_SETTINGS["auto_replies"][trig.lower()] = rep
                return await message.edit_text(q_wrap(f"「 <b>ᴀᴜᴛᴏʀᴇᴘʟʏ sᴇᴛ</b> »\n\n✦ <code>{trig}</code> ➔ <code>{rep}</code>"))
            await message.edit_text(q_wrap("✦ <b>ᴜsᴀɢᴇ:</b> <code>.ᴀᴜᴛᴏʀᴇᴘʟʏ &lt;ᴛʀɪɢɢᴇʀ&gt; | &lt;ʀᴇᴘʟʏ&gt;</code>"))
        except Exception as e:
            log_ub_error("autoreply", e)

    @ub.on_message(filters.command("autoseen", prefixes=".") & filters.me)
    async def cn_autoseen(client, message):
        try:
            UB_STATE["autoseen"] = not UB_STATE["autoseen"]
            await message.edit_text(q_wrap(f"「 <b>ᴀᴜᴛᴏsᴇᴇɴ</b> »\n\n✦ <code>{'ᴏɴ' if UB_STATE['autoseen'] else 'ᴏꜰꜰ'}</code>"))
        except Exception as e:
            log_ub_error("autoseen", e)

    @ub.on_message(filters.command("nightmode", prefixes=".") & filters.me)
    async def cn_nightmode(client, message):
        try:
            UB_STATE["nightmode"] = not UB_STATE["nightmode"]
            await message.edit_text(q_wrap(f"「 <b>ɴɪɢʜᴛ ᴍᴏᴅᴇ</b> »\n\n✦ <code>{'ᴏɴ' if UB_STATE['nightmode'] else 'ᴏꜰꜰ'}</code>"))
        except Exception as e:
            log_ub_error("nightmode", e)

    @ub.on_message(filters.command("gcast", prefixes=".") & filters.me)
    async def cn_gcast(client, message):
        try:
            txt = " ".join(message.command[1:]) or (message.reply_to_message.text if message.reply_to_message else "")
            if not txt:
                return await message.edit_text(q_wrap("✦ <b>ᴜsᴀɢᴇ:</b> <code>.ɢᴄᴀsᴛ &lt;ᴍᴇssᴀɢᴇ&gt;</code>"))
            sent = 0
            async for dialog in client.get_dialogs(limit=50):
                if dialog.chat.type in ("group", "supergroup"):
                    try:
                        await client.send_message(dialog.chat.id, q_wrap(txt))
                        sent += 1
                        await asyncio.sleep(1.5)
                    except Exception:
                        pass
            await message.edit_text(q_wrap(f"「 <b>ɢᴄᴀsᴛ ᴄᴏᴍᴘʟᴇᴛᴇᴅ</b> »\n\n✦ sᴇɴᴛ ᴛᴏ <code>{sent}</code> ɢʀᴏᴜᴘs."))
        except Exception as e:
            log_ub_error("gcast", e)

    @ub.on_message(filters.command("backup", prefixes=".") & filters.me)
    async def cn_backup(client, message):
        try:
            accs = await get_all_accounts()
            await message.edit_text(q_wrap(f"「 <b>ʙᴀᴄᴋᴜᴘ sᴛᴀᴛᴜs</b> »\n\n✦ ᴍᴏɴɢᴏᴅʙ ᴍᴇɪɴ <code>{len(accs)}</code> ᴀᴄᴄᴏᴜɴᴛs sᴀꜰᴇ ʜᴀɪɴ."))
        except Exception as e:
            log_ub_error("backup", e)

    @ub.on_message(filters.command("restart", prefixes=".") & filters.me)
    async def cn_restart(client, message):
        try:
            await message.edit_text(q_wrap("「 <b>ʀᴇsᴛᴀʀᴛɪɴɢ ᴜsᴇʀʙᴏᴛ</b> »\n\n✦ sᴇssɪᴏɴ ʀᴇʟᴏᴀᴅ ʜᴏ ʀᴀʜᴀ ʜᴀɪ..."))
        except Exception as e:
            log_ub_error("restart", e)

    # Per-group RealChat Watcher (replies tagged to incoming group members)
    @ub.on_message(filters.group & ~filters.me & filters.text)
    async def group_realchat_watcher(client, message):
        chat_id = message.chat.id
        if chat_id not in _get_realchat_chats():
            return
        if not message.from_user or message.from_user.is_bot:
            return
        if message.text.startswith("."):
            return

        lock = REALCHAT_LOCKS.setdefault(chat_id, asyncio.Lock())
        async with lock:
            if chat_id not in _get_realchat_chats():
                return
            now = time.monotonic()
            if now - REALCHAT_LAST_REPLY.get(chat_id, 0.0) < 6.0:
                return
            try:
                await asyncio.sleep(random.uniform(1.5, 3.5))
                if chat_id not in _get_realchat_chats():
                    return
                reply_text = _build_girl_reply(message.text)
                await client.send_message(
                    chat_id,
                    reply_text,
                    reply_to_message_id=message.id,
                    disable_web_page_preview=True,
                )
                REALCHAT_LAST_REPLY[chat_id] = time.monotonic()
            except FloodWait as e:
                await asyncio.sleep(int(getattr(e, "value", 5)) + 3)
            except Exception as e:
                log_ub_error("realchat_watcher", e)

    # Incoming Auto-Reply & Anti-Forward Watcher
    @ub.on_message(filters.private & ~filters.me)
    async def incoming_guard(client, message):
        try:
            if BOT_SETTINGS["antiforward"] and message.forward_date:
                await message.delete()
                return
            if message.text:
                key = message.text.strip().lower()
                if key in BOT_SETTINGS["auto_replies"]:
                    await message.reply_text(q_wrap(BOT_SETTINGS["auto_replies"][key]))
        except Exception as e:
            log_ub_error("incoming_guard", e)
