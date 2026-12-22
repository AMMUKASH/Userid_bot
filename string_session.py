import asyncio
import base64
import struct
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, Message
from pyrogram.errors import (
    ApiIdInvalid, PhoneNumberInvalid, PhoneCodeInvalid,
    PhoneCodeExpired, SessionPasswordNeeded, PasswordHashInvalid
)
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import (
    ApiIdInvalidError, PhoneNumberInvalidError, PhoneCodeInvalidError,
    PhoneCodeExpiredError, SessionPasswordNeededError, PasswordHashInvalidError
)

# Aapke config.py se LOG_GROUP_ID import karein
try:
    from config import LOG_GROUP_ID
except ImportError:
    LOG_GROUP_ID = None  # Ya yahan apna -100... log group ID daal dein

# User state store karne ke liye (in-memory)
SESSION_STATES = {}


# Colored Button Helper (Telegram Bot API styles support ke saath fallback)
def make_btn(text, callback_data, style="primary"):
    try:
        return InlineKeyboardButton(text, callback_data=callback_data, style=style)
    except TypeError:
        # Agar installed pyrogram version purana ho to bina crash hue normal button return karega
        return InlineKeyboardButton(text, callback_data=callback_data)


def session_lib_keyboard():
    return InlineKeyboardMarkup([
        [
            make_btn("⚡ ᴛᴇʟᴇᴛʜᴏɴ", "str_lib:telethon", style="primary"),
            make_btn("🔥 ᴘʏʀᴏɢʀᴀᴍ", "str_lib:pyrogram", style="danger"),
        ],
        [
            make_btn("🔙 ʙᴀᴄᴋ", "str_cancel", style="default"),
        ]
    ])


def session_ver_keyboard(lib: str):
    return InlineKeyboardMarkup([
        [
            make_btn(f"✨ {lib.upper()} ᴠ1", f"str_ver:{lib}:v1", style="success"),
            make_btn(f"🚀 {lib.upper()} ᴠ2", f"str_ver:{lib}:v2", style="primary"),
        ],
        [
            make_btn("🔙 ʙᴀᴄᴋ", "create_string_session", style="default"),
        ]
    ])


def cancel_keyboard():
    return InlineKeyboardMarkup([
        [make_btn("❌ ᴄᴀɴᴄᴇʟ ᴘʀᴏᴄᴇss", "str_cancel", style="danger")]
    ])


# Pyrogram v2 string ko v1 format mein convert karne ka helper (agar v1 select ho)
def pyro_v2_to_v1_string(v2_string: str) -> str:
    try:
        padded = v2_string + "=" * (-len(v2_string) % 4)
        raw = base64.urlsafe_b64decode(padded)
        if len(raw) == 271:
            dc_id, api_id, test_mode, auth_key, user_id, is_bot = struct.unpack(
                ">B I ? 256s Q ?", raw
            )
            return base64.urlsafe_b64encode(
                struct.pack(">B?256sI?", dc_id, test_mode, auth_key, user_id, is_bot)
            ).decode().rstrip("=")
    except Exception:
        pass
    return v2_string


async def send_log(bot: Client, user, lib: str, version: str):
    if not LOG_GROUP_ID:
        return
    mention = f"<a href='tg://user?id={user.id}'>{user.first_name}</a>"
    username = f"@{user.username}" if user.username else "ɴᴏɴᴇ"
    text = (
        f"<blockquote><b>#Sᴛʀɪɴɢ_Sᴇssɪᴏɴ_Gᴇɴᴇʀᴀᴛᴇᴅ</b>\n\n"
        f"👤 <b>ᴜsᴇʀ:</b> {mention}\n"
        f"🆔 <b>ɪᴅ:</b> <code>{user.id}</code>\n"
        f"🔗 <b>ᴜsᴇʀɴᴀᴍᴇ:</b> {username}\n"
        f"📦 <b>ʟɪʙʀᴀʀʏ:</b> <code>{lib.upper()} ({version.upper()})</code>\n"
        f"✅ <b>sᴛᴀᴛᴜs:</b> <code>sᴇɴᴛ ᴛᴏ sᴀᴠᴇᴅ ᴍᴇssᴀɢᴇs</code></blockquote>"
    )
    try:
        await bot.send_message(LOG_GROUP_ID, text)
    except Exception as e:
        print(f"[LOG ERROR] {e}")


async def cleanup_client(state: dict):
    client = state.get("client")
    if client:
        try:
            await client.disconnect()
        except Exception:
            pass


def register_string_session_handlers(app: Client):

    # 1. Start Menu se "Create String Session" button click
    @app.on_callback_query(filters.regex("^create_string_session$"))
    async def cb_open_string_menu(client: Client, cb: CallbackQuery):
        text = (
            "<blockquote><b>✨ ᴄʀᴇᴀᴛᴇ sᴛʀɪɴɢ sᴇssɪᴏɴ</b>\n\n"
            "ɴɪᴄʜᴇ ᴅɪʏᴇ ɢᴀʏᴇ ᴏᴘᴛɪᴏɴs ᴍᴇ ꜱᴇ ᴀᴘɴɪ ʟɪʙʀᴀʀʏ ᴄʜᴏᴏsᴇ ᴋᴀʀᴇɪɴ:\n"
            "• ⚡ <b>ᴛᴇʟᴇᴛʜᴏɴ</b> — ғᴀsᴛ & ʟɪɢʜᴛᴡᴇɪɢʜᴛ\n"
            "• 🔥 <b>ᴘʏʀᴏɢʀᴀᴍ</b> — ᴍᴏᴅᴇʀɴ & ғᴇᴀᴛᴜʀᴇ-ʀɪᴄʜ</blockquote>"
        )
        await cb.message.edit_text(text, reply_markup=session_lib_keyboard())

    # 2. Library choose karne ke baad V1 / V2 buttons
    @app.on_callback_query(filters.regex("^str_lib:(telethon|pyrogram)$"))
    async def cb_choose_lib(client: Client, cb: CallbackQuery):
        lib = cb.matches[0].group(1)
        text = (
            f"<blockquote><b>🎯 {lib.upper()} ᴠᴇʀsɪᴏɴ sᴇʟᴇᴄᴛ ᴋᴀʀᴇɪɴ</b>\n\n"
            f"ᴀᴀᴘ <b>{lib.upper()} ᴠ1</b> ʏᴀ <b>{lib.upper()} ᴠ2</b> ᴋᴀ sᴛʀɪɴɢ sᴇssɪᴏɴ ʙᴀɴᴀɴᴀ ᴄʜᴀʜᴛᴇ ʜᴀɪɴ?</blockquote>"
        )
        await cb.message.edit_text(text, reply_markup=session_ver_keyboard(lib))

    # 3. Version choose karne ke baad API ID maangna
    @app.on_callback_query(filters.regex("^str_ver:(telethon|pyrogram):(v1|v2)$"))
    async def cb_choose_ver(client: Client, cb: CallbackQuery):
        lib, version = cb.matches[0].group(1), cb.matches[0].group(2)
        user_id = cb.from_user.id

        if user_id in SESSION_STATES:
            await cleanup_client(SESSION_STATES[user_id])

        SESSION_STATES[user_id] = {
            "step": "api_id",
            "lib": lib,
            "version": version,
        }

        text = (
            f"<blockquote><b>🛠️ {lib.upper()} ({version.upper()}) sᴇssɪᴏɴ ɢᴇɴᴇʀᴀᴛᴏʀ</b>\n\n"
            f"📌 <b>sᴛᴇᴘ 1/5:</b> ᴀᴘɴᴀ <code>API_ID</code> ʙʜᴇᴊᴇɪɴ.\n"
            f"<i>(my.telegram.org se lein)</i></blockquote>"
        )
        await cb.message.edit_text(text, reply_markup=cancel_keyboard())

    # 4. Cancel button
    @app.on_callback_query(filters.regex("^str_cancel$"))
    async def cb_cancel(client: Client, cb: CallbackQuery):
        user_id = cb.from_user.id
        state = SESSION_STATES.pop(user_id, None)
        if state:
            await cleanup_client(state)
        await cb.message.edit_text(
            "<blockquote><b>❌ ᴘʀᴏᴄᴇss ᴄᴀɴᴄᴇʟʟᴇᴅ!</b>\n\n"
            "ᴅᴏʙᴀʀᴀ sᴛᴀʀᴛ ᴋᴀʀɴᴇ ᴋᴇ ʟɪʏᴇ /start ᴅᴀʙᴀʏᴇɪɴ.</blockquote>"
        )

    # 5. Step-by-step Text Input Handler (sirf private chat me active state par)
    @app.on_message(filters.private & filters.text & ~filters.command(["start", "help", "cancel"]))
    async def handle_session_inputs(bot: Client, message: Message):
        user_id = message.from_user.id
        if user_id not in SESSION_STATES:
            return

        state = SESSION_STATES[user_id]
        step = state["step"]
        lib = state["lib"]
        version = state["version"]
        text_in = message.text.strip()

        # STEP 1: API ID
        if step == "api_id":
            if not text_in.isdigit():
                return await message.reply(
                    "<blockquote>⚠️ <b>ɪɴᴠᴀʟɪᴅ ᴀᴘɪ ɪᴅ!</b>\nsɪʀғ ɴᴜᴍʙᴇʀs ʙʜᴇᴊᴇɪɴ.</blockquote>",
                    reply_markup=cancel_keyboard()
                )
            state["api_id"] = int(text_in)
            state["step"] = "api_hash"
            return await message.reply(
                "<blockquote>📌 <b>sᴛᴇᴘ 2/5:</b> ᴀʙ ᴀᴘɴᴀ <code>API_HASH</code> ʙʜᴇᴊᴇɪɴ.</blockquote>",
                reply_markup=cancel_keyboard()
            )

        # STEP 2: API HASH
        if step == "api_hash":
            if len(text_in) < 10:
                return await message.reply(
                    "<blockquote>⚠️ <b>ɪɴᴠᴀʟɪᴅ ᴀᴘɪ ʜᴀsʜ!</b>\nsᴀʜɪ API_HASH ʙʜᴇᴊᴇɪɴ.</blockquote>",
                    reply_markup=cancel_keyboard()
                )
            state["api_hash"] = text_in
            state["step"] = "phone"
            return await message.reply(
                "<blockquote>📌 <b>sᴛᴇᴘ 3/5:</b> ᴀʙ ᴀᴘɴᴀ <b>ᴘʜᴏɴᴇ ɴᴜᴍʙᴇʀ</b> ʙʜᴇᴊᴇɪɴ.\n"
                "<i>ᴇxᴀᴍᴘʟᴇ: <code>+919876543210</code></i></blockquote>",
                reply_markup=cancel_keyboard()
            )

        # STEP 3: PHONE NUMBER -> OTP bhejna
        if step == "phone":
            state["phone"] = text_in
            status_msg = await message.reply("<blockquote>⏳ <b>ᴏᴛᴘ ʙʜᴇᴊ ʀᴀʜᴀ ʜᴏᴏɴ...</b></blockquote>")
            try:
                if lib == "pyrogram":
                    cli = Client(
                        name=f"str_{user_id}",
                        api_id=state["api_id"],
                        api_hash=state["api_hash"],
                        in_memory=True
                    )
                    await cli.connect()
                    sent = await cli.send_code(text_in)
                    state["client"] = cli
                    state["phone_code_hash"] = sent.phone_code_hash
                else:
                    cli = TelegramClient(
                        StringSession(),
                        state["api_id"],
                        state["api_hash"]
                    )
                    await cli.connect()
                    sent = await cli.send_code_request(text_in)
                    state["client"] = cli
                    state["phone_code_hash"] = sent.phone_code_hash

                state["step"] = "otp"
                await status_msg.edit_text(
                    "<blockquote>📌 <b>sᴛᴇᴘ 4/5:</b> ᴏᴛᴘ ʙʜᴇᴊ ᴅɪʏᴀ ɢᴀʏᴀ ʜᴀɪ!\n\n"
                    "ᴏᴛᴘ ɪs ғᴏʀᴍᴀᴛ ᴍᴇ ʙʜᴇᴊᴇɪɴ: <code>1 2 3 4 5</code>\n"
                    "<i>(sᴘᴀᴄᴇ ᴅᴇᴋᴀʀ ʙʜᴇᴊᴇɪɴ ᴛᴀᴋɪ ᴇxᴘɪʀᴇ ɴᴀ ʜᴏ)</i></blockquote>",
                    reply_markup=cancel_keyboard()
                )
            except (ApiIdInvalid, ApiIdInvalidError):
                await cleanup_client(state)
                SESSION_STATES.pop(user_id, None)
                await status_msg.edit_text("<blockquote>❌ <b>API_ID / API_HASH ɢᴀʟᴀᴛ ʜᴀɪ!</b>\nᴅᴏʙᴀʀᴀ try karein.</blockquote>")
            except (PhoneNumberInvalid, PhoneNumberInvalidError):
                await cleanup_client(state)
                SESSION_STATES.pop(user_id, None)
                await status_msg.edit_text("<blockquote>❌ <b>ᴘʜᴏɴᴇ ɴᴜᴍʙᴇʀ ɢᴀʟᴀᴛ ʜᴀɪ!</b>\nCountry code (+91...) ke saath bhejein.</blockquote>")
            except Exception as e:
                await cleanup_client(state)
                SESSION_STATES.pop(user_id, None)
                await status_msg.edit_text(f"<blockquote>❌ <b>ᴇʀʀᴏʀ:</b> <code>{e}</code></blockquote>")
            return

        # STEP 4: OTP VERIFY
        if step == "otp":
            otp = text_in.replace(" ", "").replace("-", "")
            cli = state["client"]
            status_msg = await message.reply("<blockquote>⏳ <b>ᴏᴛᴘ ᴠᴇʀɪғʏ ʜᴏ ʀᴀʜᴀ ʜᴀɪ...</b></blockquote>")
            try:
                if lib == "pyrogram":
                    await cli.sign_in(state["phone"], state["phone_code_hash"], otp)
                else:
                    await cli.sign_in(state["phone"], otp, phone_code_hash=state["phone_code_hash"])

                await finish_and_send_session(bot, message, state, status_msg)
            except (SessionPasswordNeeded, SessionPasswordNeededError):
                state["step"] = "2fa"
                await status_msg.edit_text(
                    "<blockquote>🔐 <b>sᴛᴇᴘ 5/5 (2ꜰᴀ):</b> ᴀᴀᴘᴋᴇ ᴀᴄᴄᴏᴜɴᴛ ᴘᴀʀ <b>ᴛᴡᴏ-sᴛᴇᴘ ᴠᴇʀɪғɪᴄᴀᴛɪᴏɴ</b> ʟᴀɢᴀ ʜᴀɪ.\n\n"
                    "ᴀᴘɴᴀ <b>2FA Password</b> ʙʜᴇᴊᴇɪɴ:</blockquote>",
                    reply_markup=cancel_keyboard()
                )
            except (PhoneCodeInvalid, PhoneCodeInvalidError):
                await status_msg.edit_text(
                    "<blockquote>⚠️ <b>ᴏᴛᴘ ɢᴀʟᴀᴛ ʜᴀɪ!</b> sᴀʜɪ OTP ᴅᴏʙᴀʀᴀ ʙʜᴇᴊᴇɪɴ.</blockquote>",
                    reply_markup=cancel_keyboard()
                )
            except (PhoneCodeExpired, PhoneCodeExpiredError):
                await cleanup_client(state)
                SESSION_STATES.pop(user_id, None)
                await status_msg.edit_text("<blockquote>❌ <b>ᴏᴛᴘ ᴇxᴘɪʀᴇ ʜᴏ ɢᴀʏᴀ!</b>\nᴅᴏʙᴀʀᴀ sᴛᴀʀᴛ ᴋᴀʀᴇɪɴ.</blockquote>")
            except Exception as e:
                await cleanup_client(state)
                SESSION_STATES.pop(user_id, None)
                await status_msg.edit_text(f"<blockquote>❌ <b>ᴇʀʀᴏʀ:</b> <code>{e}</code></blockquote>")
            return

        # STEP 5: 2FA PASSWORD
        if step == "2fa":
            cli = state["client"]
            status_msg = await message.reply("<blockquote>⏳ <b>2ꜰᴀ ᴠᴇʀɪғʏ ʜᴏ ʀᴀʜᴀ ʜᴀɪ...</b></blockquote>")
            try:
                if lib == "pyrogram":
                    await cli.check_password(text_in)
                else:
                    await cli.sign_in(password=text_in)

                await finish_and_send_session(bot, message, state, status_msg)
            except (PasswordHashInvalid, PasswordHashInvalidError):
                await status_msg.edit_text(
                    "<blockquote>⚠️ <b>2ꜰᴀ ᴘᴀssᴡᴏʀᴅ ɢᴀʟᴀᴛ ʜᴀɪ!</b> ᴅᴏʙᴀʀᴀ ʙʜᴇᴊᴇɪɴ.</blockquote>",
                    reply_markup=cancel_keyboard()
                )
            except Exception as e:
                await cleanup_client(state)
                SESSION_STATES.pop(user_id, None)
                await status_msg.edit_text(f"<blockquote>❌ <b>ᴇʀʀᴏʀ:</b> <code>{e}</code></blockquote>")


async def finish_and_send_session(bot: Client, message: Message, state: dict, status_msg: Message):
    user = message.from_user
    lib = state["lib"]
    version = state["version"]
    cli = state["client"]

    if lib == "pyrogram":
        session_str = await cli.export_session_string()
        if version == "v1":
            session_str = pyro_v2_to_v1_string(session_str)
    else:
        session_str = cli.session.save()

    caption = (
        f"<blockquote><b>✅ {lib.upper()} ({version.upper()}) sᴛʀɪɴɢ sᴇssɪᴏɴ</b>\n\n"
        f"<code>{session_str}</code>\n\n"
        f"⚠️ <i>ɪs sᴛʀɪɴɢ ᴋᴏ ᴋɪsɪ ᴋᴇ sᴀᴀᴛʜ sʜᴀʀᴇ ɴᴀ ᴋᴀʀᴇɪɴ!</i></blockquote>"
    )

    # Saved Messages ("me") me bhejna
    await cli.send_message("me", caption)
    await cleanup_client(state)
    SESSION_STATES.pop(user.id, None)

    await status_msg.edit_text(
        f"<blockquote><b>🎉 sᴛʀɪɴɢ sᴇssɪᴏɴ ʙᴀɴ ɢᴀʏᴀ!</b>\n\n"
        f"ᴀᴀᴘᴋᴀ <b>{lib.upper()} {version.upper()}</b> sᴇssɪᴏɴ ᴀᴀᴘᴋᴇ <b>sᴀᴠᴇᴅ ᴍᴇssᴀɢᴇs</b> ᴍᴇ ʙʜᴇᴊ ᴅɪʏᴀ ɢᴀʏᴀ ʜᴀɪ.</blockquote>"
    )

    # Log group alert
    await send_log(bot, user, lib, version)
