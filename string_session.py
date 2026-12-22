import base64
import struct
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, CallbackQuery, Message
from pyrogram.errors import (
    ApiIdInvalid, PhoneNumberInvalid, PhoneCodeInvalid,
    PhoneCodeExpired, SessionPasswordNeeded, PasswordHashInvalid
)
import config
from ui_menus import btn, q_wrap

try:
    from telethon import TelegramClient
    from telethon.sessions import StringSession
    from telethon.errors import (
        ApiIdInvalidError, PhoneNumberInvalidError, PhoneCodeInvalidError,
        PhoneCodeExpiredError, SessionPasswordNeededError, PasswordHashInvalidError
    )
    HAS_TELETHON = True
except ImportError:
    HAS_TELETHON = False

SESSION_STATES = {}

LOG_GROUP_ID = (
    getattr(config, "LOG_GROUP_ID", None)
    or getattr(config, "LOGGER_ID", None)
    or getattr(config, "LOG_CHANNEL", None)
)


def session_lib_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            btn("⚡ ᴛᴇʟᴇᴛʜᴏɴ", callback_data="str_lib:telethon", style="primary"),
            btn("🔥 ᴘʏʀᴏɢʀᴀᴍ", callback_data="str_lib:pyrogram", style="danger"),
        ],
        [
            btn("🔙 ʙᴀᴄᴋ", callback_data="back_start", style="primary"),
        ],
    ])


def session_ver_keyboard(lib: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            btn(f"✨ {lib.upper()} ᴠ1", callback_data=f"str_ver:{lib}:v1", style="success"),
            btn(f"🚀 {lib.upper()} ᴠ2", callback_data=f"str_ver:{lib}:v2", style="primary"),
        ],
        [
            btn("🔙 ʙᴀᴄᴋ", callback_data="create_string_session", style="primary"),
        ],
    ])


def cancel_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [btn("❌ ᴄᴀɴᴄᴇʟ", callback_data="str_cancel", style="danger")]
    ])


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


async def cleanup_client(state: dict):
    cli = state.get("client")
    if cli:
        try:
            await cli.disconnect()
        except Exception:
            pass


async def send_log(bot: Client, user, lib: str, version: str):
    if not LOG_GROUP_ID:
        return
    mention = f"<a href='tg://user?id={user.id}'>{user.first_name}</a>"
    username = f"@{user.username}" if user.username else "ɴᴏɴᴇ"
    text = q_wrap(
        "「 **sᴛʀɪɴɢ sᴇssɪᴏɴ ɢᴇɴᴇʀᴀᴛᴇᴅ** »\n\n"
        f"✦ **ᴜsᴇʀ:** {mention}\n"
        f"✦ **ɪᴅ:** `{user.id}`\n"
        f"✦ **ᴜsᴇʀɴᴀᴍᴇ:** {username}\n"
        f"✦ **ʟɪʙʀᴀʀʏ:** `{lib.upper()} ({version.upper()})`\n"
        "✦ **sᴛᴀᴛᴜs:** `sᴇɴᴛ ᴛᴏ sᴀᴠᴇᴅ ᴍᴇssᴀɢᴇs`"
    )
    try:
        await bot.send_message(LOG_GROUP_ID, text)
    except Exception as e:
        print(f"[LOG ERROR] {e}")


def register_string_session_handlers(app: Client):

    @app.on_callback_query(filters.regex("^create_string_session$"))
    async def cb_open_string_menu(client: Client, cb: CallbackQuery):
        text = q_wrap(
            "「 **ᴄʀᴇᴀᴛᴇ sᴛʀɪɴɢ sᴇssɪᴏɴ** »\n\n"
            "✦ **ᴍᴜsɪᴄ ʙᴏᴛ ᴋᴇ ʟɪʏᴇ:** `ᴘʏʀᴏɢʀᴀᴍ ᴠ2` ʀᴇᴄᴏᴍᴍᴇɴᴅᴇᴅ ʜᴀɪ.\n"
            "✦ **ᴛᴇʟᴇᴛʜᴏɴ** ʏᴀ **ᴘʏʀᴏɢʀᴀᴍ** sᴇʟᴇᴄᴛ ᴋᴀʀᴇɪɴ."
        )
        await cb.message.edit_text(text, reply_markup=session_lib_keyboard())

    @app.on_callback_query(filters.regex("^str_lib:(telethon|pyrogram)$"))
    async def cb_choose_lib(client: Client, cb: CallbackQuery):
        lib = cb.matches[0].group(1)
        if lib == "telethon" and not HAS_TELETHON:
            return await cb.answer(
                "Telethon installed nahi hai. Music bot ke liye Pyrogram V2 use karein.",
                show_alert=True,
            )
        text = q_wrap(
            f"「 **{lib.upper()} ᴠᴇʀsɪᴏɴ** »\n\n"
            f"✦ **{lib.upper()} ᴠ1** ʏᴀ **{lib.upper()} ᴠ2** sᴇʟᴇᴄᴛ ᴋᴀʀᴇɪɴ."
        )
        await cb.message.edit_text(text, reply_markup=session_ver_keyboard(lib))

    @app.on_callback_query(filters.regex("^str_ver:(telethon|pyrogram):(v1|v2)$"))
    async def cb_choose_ver(client: Client, cb: CallbackQuery):
        lib, version = cb.matches[0].group(1), cb.matches[0].group(2)
        if lib == "telethon" and not HAS_TELETHON:
            return await cb.answer("Telethon installed nahi hai.", show_alert=True)

        user_id = cb.from_user.id
        if user_id in SESSION_STATES:
            await cleanup_client(SESSION_STATES[user_id])

        SESSION_STATES[user_id] = {
            "step": "api_id",
            "lib": lib,
            "version": version,
        }

        text = q_wrap(
            f"「 **{lib.upper()} ({version.upper()})** »\n\n"
            "✦ **sᴛᴇᴘ 1/5:** ᴀᴘɴᴀ `API_ID` ʙʜᴇᴊᴇɪɴ."
        )
        await cb.message.edit_text(text, reply_markup=cancel_keyboard())

    @app.on_callback_query(filters.regex("^str_cancel$"))
    async def cb_cancel(client: Client, cb: CallbackQuery):
        user_id = cb.from_user.id
        state = SESSION_STATES.pop(user_id, None)
        if state:
            await cleanup_client(state)
        await cb.message.edit_text(
            q_wrap("「 **ᴄᴀɴᴄᴇʟʟᴇᴅ** »\n\n✦ ᴘʀᴏᴄᴇss ʀᴏᴋ ᴅɪʏᴀ ɢᴀʏᴀ ʜᴀɪ.")
        )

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

        if step == "api_id":
            if not text_in.isdigit():
                return await message.reply(
                    q_wrap("✦ sɪʀғ ɴᴜᴍʙᴇʀ `API_ID` ʙʜᴇᴊᴇɪɴ."),
                    reply_markup=cancel_keyboard(),
                )
            state["api_id"] = int(text_in)
            state["step"] = "api_hash"
            return await message.reply(
                q_wrap("✦ **sᴛᴇᴘ 2/5:** ᴀᴘɴᴀ `API_HASH` ʙʜᴇᴊᴇɪɴ."),
                reply_markup=cancel_keyboard(),
            )

        if step == "api_hash":
            if len(text_in) < 10:
                return await message.reply(
                    q_wrap("✦ sᴀʜɪ `API_HASH` ʙʜᴇᴊᴇɪɴ."),
                    reply_markup=cancel_keyboard(),
                )
            state["api_hash"] = text_in
            state["step"] = "phone"
            return await message.reply(
                q_wrap("✦ **sᴛᴇᴘ 3/5:** ᴀᴘɴᴀ **ᴘʜᴏɴᴇ ɴᴜᴍʙᴇʀ** (`+91...`) ʙʜᴇᴊᴇɪɴ."),
                reply_markup=cancel_keyboard(),
            )

        if step == "phone":
            state["phone"] = text_in
            status_msg = await message.reply(q_wrap("✦ ᴏᴛᴘ ʙʜᴇᴊ ʀᴀʜᴀ ʜᴏᴏɴ..."))
            try:
                if lib == "pyrogram":
                    cli = Client(
                        name=f"str_{user_id}",
                        api_id=state["api_id"],
                        api_hash=state["api_hash"],
                        in_memory=True,
                    )
                    await cli.connect()
                    sent = await cli.send_code(text_in)
                else:
                    cli = TelegramClient(
                        StringSession(),
                        state["api_id"],
                        state["api_hash"],
                    )
                    await cli.connect()
                    sent = await cli.send_code_request(text_in)

                state["client"] = cli
                state["phone_code_hash"] = sent.phone_code_hash
                state["step"] = "otp"
                await status_msg.edit_text(
                    q_wrap("✦ **sᴛᴇᴘ 4/5:** **ᴏᴛᴘ** ʙʜᴇᴊᴇɪɴ (`1 2 3 4 5`)."),
                    reply_markup=cancel_keyboard(),
                )
            except (ApiIdInvalid, *( (ApiIdInvalidError,) if HAS_TELETHON else () )):
                await cleanup_client(state)
                SESSION_STATES.pop(user_id, None)
                await status_msg.edit_text(q_wrap("✦ `API_ID` / `API_HASH` ɢᴀʟᴀᴛ ʜᴀɪ."))
            except (PhoneNumberInvalid, *( (PhoneNumberInvalidError,) if HAS_TELETHON else () )):
                await cleanup_client(state)
                SESSION_STATES.pop(user_id, None)
                await status_msg.edit_text(q_wrap("✦ ᴘʜᴏɴᴇ ɴᴜᴍʙᴇʀ ɢᴀʟᴀᴛ ʜᴀɪ."))
            except Exception as e:
                await cleanup_client(state)
                SESSION_STATES.pop(user_id, None)
                await status_msg.edit_text(q_wrap(f"✦ ᴇʀʀᴏʀ: `{e}`"))
            return

        if step == "otp":
            otp = text_in.replace(" ", "").replace("-", "")
            cli = state["client"]
            status_msg = await message.reply(q_wrap("✦ ᴏᴛᴘ ᴠᴇʀɪғʏ ʜᴏ ʀᴀʜᴀ ʜᴀɪ..."))
            try:
                if lib == "pyrogram":
                    await cli.sign_in(state["phone"], state["phone_code_hash"], otp)
                else:
                    await cli.sign_in(state["phone"], otp, phone_code_hash=state["phone_code_hash"])
                await finish_and_send_session(bot, message, state, status_msg)
            except (SessionPasswordNeeded, *( (SessionPasswordNeededError,) if HAS_TELETHON else () )):
                state["step"] = "2fa"
                await status_msg.edit_text(
                    q_wrap("✦ **sᴛᴇᴘ 5/5:** **2ꜰᴀ ᴘᴀssᴡᴏʀᴅ** ʙʜᴇᴊᴇɪɴ."),
                    reply_markup=cancel_keyboard(),
                )
            except (PhoneCodeInvalid, *( (PhoneCodeInvalidError,) if HAS_TELETHON else () )):
                await status_msg.edit_text(
                    q_wrap("✦ ᴏᴛᴘ ɢᴀʟᴀᴛ ʜᴀɪ, ᴅᴏʙᴀʀᴀ ʙʜᴇᴊᴇɪɴ."),
                    reply_markup=cancel_keyboard(),
                )
            except (PhoneCodeExpired, *( (PhoneCodeExpiredError,) if HAS_TELETHON else () )):
                await cleanup_client(state)
                SESSION_STATES.pop(user_id, None)
                await status_msg.edit_text(q_wrap("✦ ᴏᴛᴘ ᴇxᴘɪʀᴇ ʜᴏ ɢᴀʏᴀ."))
            except Exception as e:
                await cleanup_client(state)
                SESSION_STATES.pop(user_id, None)
                await status_msg.edit_text(q_wrap(f"✦ ᴇʀʀᴏʀ: `{e}`"))
            return

        if step == "2fa":
            cli = state["client"]
            status_msg = await message.reply(q_wrap("✦ 2ꜰᴀ ᴠᴇʀɪғʏ ʜᴏ ʀᴀʜᴀ ʜᴀɪ..."))
            try:
                if lib == "pyrogram":
                    await cli.check_password(text_in)
                else:
                    await cli.sign_in(password=text_in)
                await finish_and_send_session(bot, message, state, status_msg)
            except (PasswordHashInvalid, *( (PasswordHashInvalidError,) if HAS_TELETHON else () )):
                await status_msg.edit_text(
                    q_wrap("✦ 2ꜰᴀ ᴘᴀssᴡᴏʀᴅ ɢᴀʟᴀᴛ ʜᴀɪ, ᴅᴏʙᴀʀᴀ ʙʜᴇᴊᴇɪɴ."),
                    reply_markup=cancel_keyboard(),
                )
            except Exception as e:
                await cleanup_client(state)
                SESSION_STATES.pop(user_id, None)
                await status_msg.edit_text(q_wrap(f"✦ ᴇʀʀᴏʀ: `{e}`"))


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

    saved_text = q_wrap(
        f"「 **{lib.upper()} ({version.upper()}) sᴛʀɪɴɢ sᴇssɪᴏɴ** »\n\n"
        f"`{session_str}`"
    )
    await cli.send_message("me", saved_text)
    await cleanup_client(state)
    SESSION_STATES.pop(user.id, None)

    await status_msg.edit_text(
        q_wrap(
            "「 **sᴇssɪᴏɴ ʀᴇᴀᴅʏ** »\n\n"
            f"✦ **{lib.upper()} {version.upper()}** sᴛʀɪɴɢ **sᴀᴠᴇᴅ ᴍᴇssᴀɢᴇs** ᴍᴇɪɴ ʙʜᴇᴊ ᴅɪʏᴀ ɢᴀʏᴀ ʜᴀɪ."
        )
    )
    await send_log(bot, user, lib, version)
