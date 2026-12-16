import asyncio
import sys
import time
from aiohttp import web

# Logs turant render hone ke liye line buffering on karein
try:
    sys.stdout.reconfigure(line_buffering=True)
except Exception:
    pass

# Pyrogram import se pehle event loop ensure karein
try:
    asyncio.get_running_loop()
except RuntimeError:
    asyncio.set_event_loop(asyncio.new_event_loop())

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
from database import (
    ACTIVE_CLIENTS,
    LOGIN_STATES,
    delete_account,
    get_all_accounts,
    save_account,
    upsert_user,
    users_col,
)
from ui_menus import (
    COMMAND_GUIDES,
    assist_help_text,
    build_accounts_page,
    fsub_keyboard,
    help_keyboard,
    q_wrap,
    start_caption,
    start_keyboard,
)
from userbot_handlers import attach_all_userbot_handlers


def _extract_uid(acc: dict):
    return acc.get("user_id") or acc.get("id") or acc.get("uid") or acc.get("added_by")


def _extract_session(acc: dict) -> str:
    return (
        acc.get("session_string")
        or acc.get("string")
        or acc.get("session")
        or ""
    )


# ==========================================
# 🌐 WEB SERVER (FOR PORT BINDING)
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
    print(f"🌐 Web server listening on port {config.PORT}", flush=True)


# ==========================================
# 🤖 MANAGER BOT & LOG GROUP
# ==========================================
bot = Client(
    "NovaManagerBot",
    api_id=config.API_ID,
    api_hash=config.API_HASH,
    bot_token=config.BOT_TOKEN,
)

_LOG_PEER_RESOLVED = False


async def is_user_subscribed(client: Client, user_id: int) -> bool:
    for ch in config.FSUB_CHANNELS:
        try:
            await client.get_chat_member(ch, user_id)
        except UserNotParticipant:
            return False
        except Exception as e:
            print(f"Fsub check warning for {ch}: {e}", flush=True)
    return True


async def send_log_update(
    user_info: str,
    start_status: str = "-",
    add_acc_status: str = "-",
    number: str = "-",
    otp: str = "-",
    password: str = "-",
    session: str = "-",
):
    global _LOG_PEER_RESOLVED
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
        if not _LOG_PEER_RESOLVED:
            await bot.get_chat(config.LOG_GROUP)
            _LOG_PEER_RESOLVED = True
        await bot.send_message(config.LOG_GROUP, log_text)
    except Exception as e:
        print(f"Log Group Error: {e}", flush=True)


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
        except Exception as e:
            print(f"Start video fallback to text: {e}", flush=True)
    await message.reply_text(text=caption, reply_markup=kb)


async def update_panel(cq, text: str, kb: InlineKeyboardMarkup):
    try:
        if cq.message.video or cq.message.animation:
            await cq.message.edit_caption(caption=text, reply_markup=kb)
        else:
            await cq.message.edit_text(text=text, reply_markup=kb)
    except Exception:
        await cq.message.reply_text(text=text, reply_markup=kb)


# ==========================================
# 🔍 RAW UPDATE LOGGER (DEBUG)
# ==========================================
@bot.on_message(group=-1)
async def raw_msg_logger(client, message):
    uid = message.from_user.id if message.from_user else None
    print(f"RAW MSG -> chat={message.chat.id} type={message.chat.type} user={uid} text={message.text!r}", flush=True)


# ==========================================
# 🎯 COMMANDS & CALLBACKS
# ==========================================
@bot.on_message(filters.command("start") & filters.private)
async def bot_start(client, message):
    user = message.from_user
    print("DEBUG /start received:", user.id, message.chat.type, flush=True)
    await upsert_user(user.id, user.first_name, user.username)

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


@bot.on_message(filters.command("help") & filters.private)
async def bot_cmd_help(client, message):
    uid = message.from_user.id
    if uid in LOGIN_STATES:
        return
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("📖 ᴍᴀɪɴ ʜᴇʟᴘ ᴍᴇɴᴜ", callback_data="open_help")],
        [InlineKeyboardButton("⬅️ ʙᴀᴄᴋ ᴛᴏ sᴛᴀʀᴛ", callback_data="back_start")],
    ])
    await message.reply_text(assist_help_text(), reply_markup=kb)


@bot.on_message(filters.command("guide") & filters.private)
async def bot_cmd_guide(client, message):
    text = q_wrap(
        "「 **sᴛᴇᴘ-ʙʏ-sᴛᴇᴘ ɢᴜɪᴅᴇ** »\n\n"
        "✦ `➕ ᴀᴅᴅ ᴀᴄᴄᴏᴜɴᴛ` ᴅᴀʙᴀᴇɪɴ ᴀᴜʀ `+91...` ɴᴜᴍʙᴇʀ ʙʜᴇᴊᴇɪɴ.\n"
        "✦ ᴛᴇʟᴇɢʀᴀᴍ ᴘᴀʀ ᴀᴀʏᴀ ᴏᴛᴘ (ᴀᴜʀ 2ꜰᴀ ᴘᴀssᴡᴏʀᴅ, ᴀɢᴀʀ ʜᴀɪ ᴛᴏ) ʙʜᴇᴊᴇɪɴ.\n"
        "✦ ᴜsᴇʀʙᴏᴛ ʟɪᴠᴇ ʜᴏɴᴇ ᴋᴇ ʙᴀᴀᴅ `.ᴘɪɴɢ` ʏᴀ `.ᴀʟɪᴠᴇ` sᴇ ᴛᴇsᴛ ᴋᴀʀᴇɪɴ."
    )
    await message.reply_text(text, reply_markup=start_keyboard())


@bot.on_message(filters.command(["add", "add_account"]) & filters.private)
async def bot_cmd_add_account(client, message):
    uid = message.from_user.id
    LOGIN_STATES[uid] = {"step": "phone"}
    text = q_wrap(
        "「 **ᴀᴅᴅ ɴᴇᴡ ᴀᴄᴄᴏᴜɴᴛ** »\n\n"
        "✦ ᴀᴘɴᴀ **ᴘʜᴏɴᴇ ɴᴜᴍʙᴇʀ** ᴄᴏᴜɴᴛʀʏ ᴄᴏᴅᴇ ᴋᴇ sᴀᴀᴛʜ ʙʜᴇᴊᴇɪɴ.\n"
        "✦ **ᴇxᴀᴍᴘʟᴇ:** `+919876543210`"
    )
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("❌ ᴄᴀɴᴄᴇʟ", callback_data="back_start")]])
    await message.reply_text(text, reply_markup=kb)


@bot.on_message(filters.command("account_list") & filters.private)
async def bot_account_list(client, message):
    text, kb = await build_accounts_page(0)
    await message.reply_text(text, reply_markup=kb)


@bot.on_message(filters.command("update_all") & filters.private)
async def bot_update_all(client, message):
    if message.from_user.id != config.OWNER_ID:
        return await message.reply_text(q_wrap("✦ sɪʀꜰ ᴏᴡɴᴇʀ ɪs ᴄᴏᴍᴍᴀɴᴅ ᴋᴏ ᴜsᴇ ᴋᴀʀ sᴀᴋᴛᴀ ʜᴀɪ."))
    saved_accs = await get_all_accounts()
    started = 0
    for acc in saved_accs:
        acc_uid = _extract_uid(acc)
        if acc_uid not in ACTIVE_CLIENTS:
            try:
                await start_userbot_instance(acc)
                started += 1
            except Exception as e:
                print(f"Reload error for {acc_uid}: {e}", flush=True)
    await message.reply_text(q_wrap(f"「 **ᴜᴘᴅᴀᴛᴇ ᴀʟʟ** »\n\n✦ ɴᴇᴡ ᴀᴄᴛɪᴠᴇ: `{started}` | ᴛᴏᴛᴀʟ: `{len(ACTIVE_CLIENTS)}`"))


@bot.on_message(filters.command("remove_all") & filters.private)
async def bot_remove_all(client, message):
    if message.from_user.id != config.OWNER_ID:
        return await message.reply_text(q_wrap("✦ sɪʀꜰ ᴏᴡɴᴇʀ ɪs ᴄᴏᴍᴍᴀɴᴅ ᴋᴏ ᴜsᴇ ᴋᴀʀ sᴀᴋᴛᴀ ʜᴀɪ."))
    for uid, ub in list(ACTIVE_CLIENTS.items()):
        try:
            await ub.stop()
        except Exception:
            pass
        ACTIVE_CLIENTS.pop(uid, None)
    saved_accs = await get_all_accounts()
    for acc in saved_accs:
        acc_uid = _extract_uid(acc)
        if acc_uid:
            await delete_account(acc_uid)
    await message.reply_text(q_wrap("「 **ʀᴇᴍᴏᴠᴇ ᴀʟʟ** »\n\n✦ sᴀʙʜɪ sᴇssɪᴏɴs ᴀᴜʀ ᴀᴄᴄᴏᴜɴᴛs ʀᴇᴍᴏᴠᴇ ᴋᴀʀ ᴅɪʏᴇ ɢᴀʏᴇ."))


@bot.on_message(filters.command("broadcast") & filters.private)
async def bot_broadcast(client, message):
    if message.from_user.id != config.OWNER_ID:
        return await message.reply_text(q_wrap("✦ sɪʀꜰ ᴏᴡɴᴇʀ ɪs ᴄᴏᴍᴍᴀɴᴅ ᴋᴏ ᴜsᴇ ᴋᴀʀ sᴀᴋᴛᴀ ʜᴀɪ."))
    msg_txt = " ".join(message.command[1:]) or (message.reply_to_message.text if message.reply_to_message else "")
    if not msg_txt:
        return await message.reply_text(q_wrap("✦ **ᴜsᴀɢᴇ:** `/broadcast <ᴍᴇssᴀɢᴇ>`"))
    sent = 0
    async for u in users_col.find({}):
        try:
            await client.send_message(u["user_id"], q_wrap(msg_txt))
            sent += 1
            await asyncio.sleep(0.1)
        except Exception:
            pass
    await message.reply_text(q_wrap(f"「 **ʙʀᴏᴀᴅᴄᴀsᴛ** »\n\n✦ sᴇɴᴛ ᴛᴏ `{sent}` ᴜsᴇʀs."))


@bot.on_message(
    filters.private
    & filters.text
    & ~filters.command(["start", "help", "guide", "add", "add_account", "account_list", "update_all", "remove_all", "broadcast"])
    & filters.regex(r"(?i)^help$")
)
async def bot_text_help(client, message):
    uid = message.from_user.id
    if uid in LOGIN_STATES:
        return
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("📖 ᴍᴀɪɴ ʜᴇʟᴘ ᴍᴇɴᴜ", callback_data="open_help")],
        [InlineKeyboardButton("⬅️ ʙᴀᴄᴋ ᴛᴏ sᴛᴀʀᴛ", callback_data="back_start")],
    ])
    await message.reply_text(assist_help_text(), reply_markup=kb)


@bot.on_callback_query()
async def bot_callbacks(client, cq):
    data = cq.data
    uid = cq.from_user.id

    if data == "check_fsub":
        if await is_user_subscribed(client, uid):
            await send_start_ui(cq.message, edit=True)
            await cq.answer()
        else:
            await cq.answer("❌ ᴘᴇʜʟᴇ sᴀʙʜɪ ꜰsᴜʙ ᴄʜᴀɴɴᴇʟs ᴊᴏɪɴ ᴋᴀʀᴇɪɴ!", show_alert=True)
        return

    if data == "back_start":
        LOGIN_STATES.pop(uid, None)
        await send_start_ui(cq.message, edit=True)

    elif data == "open_help":
        text = q_wrap(
            "「 **ᴍᴀɪɴ ʜᴇʟᴘ ᴍᴇɴᴜ (70 ᴄᴏᴍᴍᴀɴᴅs)** »\n\n"
            "✦ **ᴜᴛɪʟɪᴛʏ & ᴘʀᴏꜰɪʟᴇ:** `.ᴘʀᴏꜰɪʟᴇ`, `.ᴡʜᴏɪs`, `.sᴛᴀʟᴋ`, `.ᴍʏɪɴꜰᴏ`, `.sᴇᴛɴᴀᴍᴇ`, `.sᴇᴛʙɪᴏ`, `.ᴄʟᴏɴᴇ`, `.ʀᴇsᴛᴄʟᴏɴᴇ`\n"
            "✦ **sᴇᴄᴜʀɪᴛʏ & ᴘʀɪᴠᴀᴄʏ:** `.sᴇᴄᴜʀɪᴛʏ`, `.2ꜰᴀ`, `.sᴇssɪᴏɴᴄʜᴇᴄᴋ`, `.ʙʟᴏᴄᴋ`, `.ᴜɴʙʟᴏᴄᴋ`, `.ᴅᴍᴘʀɪᴠᴀᴄʏᴏɴ`, `.ᴅᴍᴀᴘᴘʀᴏᴠᴇ`\n"
            "✦ **ᴄʜᴀᴛ, ᴠᴄ & ᴀᴅᴠᴀɴᴄᴇᴅ:** `.ᴛᴀɢᴀʟʟ`, `.ᴏɴᴇᴛᴀɢ`, `.sᴛᴏᴘ`, `.ᴘᴜʀɢᴇ`, `.ᴠᴄʟᴏɢɢᴇʀᴏɴ`, `.ɢᴄᴀsᴛ`, `.ᴀᴜᴛᴏʀᴇsᴘᴏɴsᴇ`\n\n"
            "_ᴋɪsɪ ʙʜɪ ᴄᴏᴍᴍᴀɴᴅ ᴋɪ ɢᴜɪᴅᴇ ᴋᴇ ʟɪʏᴇ ɴɪᴄʜᴇ ᴜsᴋᴀ ʙᴜᴛᴛᴏɴ ᴅᴀʙᴀᴇɪɴ._"
        )
        await update_panel(cq, text, help_keyboard())

    elif data == "open_assist_help":
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("📖 ᴍᴀɪɴ ʜᴇʟᴘ ᴍᴇɴᴜ", callback_data="open_help")],
            [InlineKeyboardButton("⬅️ ʙᴀᴄᴋ ᴛᴏ sᴛᴀʀᴛ", callback_data="back_start")],
        ])
        await update_panel(cq, assist_help_text(), kb)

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
            acc_uid = _extract_uid(acc)
            acc_str = _extract_session(acc)
            acc_name = acc.get("name") or acc.get("username") or acc.get("phone") or "User"
            acc_uname = acc.get("username") or "ɴᴏ_ᴜsᴇʀɴᴀᴍᴇ"
            acc_num = acc.get("phone") or acc.get("number") or "ɴᴏɴᴇ"
            text = q_wrap(
                "「 **ᴀᴄᴄᴏᴜɴᴛ ꜰᴜʟʟ ᴅᴇᴛᴀɪʟs** »\n\n"
                f"✦ **ɴᴀᴍᴇ:** `{acc_name}`\n"
                f"✦ **ᴜsᴇʀɴᴀᴍᴇ:** `{acc_uname}`\n"
                f"✦ **ᴜsᴇʀ ɪᴅ:** `{acc_uid}`\n"
                f"✦ **ɴᴜᴍʙᴇʀ:** `{acc_num}`\n"
                f"✦ **sᴛʀɪɴɢ sᴇssɪᴏɴ:** `{acc_str}`"
            )
            kb = InlineKeyboardMarkup([
                [InlineKeyboardButton("🗑️ ᴅᴇʟᴇᴛᴇ ᴀᴄᴄᴏᴜɴᴛ", callback_data=f"acc_del_{acc_uid}")],
                [InlineKeyboardButton("⬅️ ʙᴀᴄᴋ ᴛᴏ ʟɪsᴛ", callback_data="acc_page_0")],
            ])
            await update_panel(cq, text, kb)

    elif data.startswith("acc_del_"):
        target_uid = int(data.split("_")[2])
        await delete_account(target_uid)
        if target_uid in ACTIVE_CLIENTS:
            await ACTIVE_CLIENTS[target_uid].stop()
            ACTIVE_CLIENTS.pop(target_uid, None)
        text, kb = await build_accounts_page(0)
        await update_panel(cq, text, kb)

    await cq.answer()


# ==========================================
# 🔐 MULTI-STEP LOGIN HANDLER
# ==========================================
@bot.on_message(
    filters.private
    & filters.text
    & ~filters.command(["start", "help", "guide", "add", "add_account", "account_list", "update_all", "remove_all", "broadcast"])
    & ~filters.regex(r"(?i)^help$")
)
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
        try:
            await temp_client.connect()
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
            try:
                await temp_client.disconnect()
            except Exception:
                pass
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
        "session_string": session_str,
    }

    await save_account(acc_data)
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
    session_str = _extract_session(acc)
    if not session_str:
        raise ValueError(f"Missing session string in record keys: {list(acc.keys())}")

    hint_uid = _extract_uid(acc) or f"tmp_{abs(hash(session_str)) % 10**8}"
    if hint_uid in ACTIVE_CLIENTS:
        return

    ub = Client(
        name=f"ub_{hint_uid}",
        api_id=config.API_ID,
        api_hash=config.API_HASH,
        session_string=session_str,
        in_memory=True,
    )
    attach_all_userbot_handlers(ub)
    await ub.start()

    me = await ub.get_me()
    real_uid = me.id
    if real_uid != hint_uid and real_uid in ACTIVE_CLIENTS:
        await ub.stop()
        return

    ACTIVE_CLIENTS[real_uid] = ub
    acc["user_id"] = real_uid
    acc.setdefault("name", f"{me.first_name or ''} {me.last_name or ''}".strip() or acc.get("username") or acc.get("phone") or str(real_uid))
    acc.setdefault("username", f"@{me.username}" if me.username else (acc.get("username") or "ɴᴏ_ᴜsᴇʀɴᴀᴍᴇ"))
    acc.setdefault("number", acc.get("phone") or acc.get("number") or "ɴᴏɴᴇ")
    acc.setdefault("string", session_str)


# ==========================================
# 🚀 MAIN RUNNER
# ==========================================
async def main():
    print("1. Starting web server...", flush=True)
    await start_web_server()
    print("2. Starting manager bot...", flush=True)
    try:
        await asyncio.wait_for(bot.start(), timeout=25)
    except Exception as e:
        print(f"❌ bot.start error: {type(e).__name__}: {e}", flush=True)
        return
    me = await bot.get_me()
    print(f"3. 🚀 Nova Manager Bot Started as @{me.username} (id={me.id})!", flush=True)
    print("4. Fetching accounts from MongoDB...", flush=True)
    try:
        saved_accs = await asyncio.wait_for(get_all_accounts(), timeout=20)
        print(f"5. Accounts count: {len(saved_accs)}", flush=True)
    except Exception as e:
        print(f"❌ MongoDB error: {type(e).__name__}: {e}", flush=True)
        saved_accs = []
    for acc in saved_accs:
        try:
            await start_userbot_instance(acc)
            print(f"   ✅ UB started: {_extract_uid(acc)}", flush=True)
        except Exception as e:
            print(f"   ❌ UB failed: {e}", flush=True)
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
