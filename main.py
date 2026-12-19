import asyncio
import time
import traceback
from aiohttp import web
from pyrogram import Client, filters, idle
from pyrogram.errors import (
    AuthKeyDuplicated,
    AuthKeyUnregistered,
    FloodWait,
    PasswordHashInvalid,
    PhoneCodeExpired,
    PhoneCodeInvalid,
    SessionPasswordNeeded,
    SessionRevoked,
    UserDeactivated,
    UserDeactivatedBan,
    UserNotParticipant,
)
from pyrogram.types import InlineKeyboardMarkup

import config
from database import (
    ACTIVE_CLIENTS,
    LOGIN_STATES,
    accounts_col,
    delete_account,
    delete_all_accounts,
    get_all_accounts,
    get_all_users,
    mark_account_invalid,
    save_account,
    upsert_user,
)
from ui_menus import (
    COMMAND_GUIDES,
    FSUB_CHANNELS,
    broadcast_footer_keyboard,
    btn,
    build_accounts_page,
    fsub_keyboard,
    fsub_text,
    guide_text,
    help_keyboard,
    q_wrap,
    start_caption,
    start_keyboard,
)
from userbot_handlers import attach_all_userbot_handlers

DEAD_SESSION_ERRORS = (
    AuthKeyDuplicated,
    AuthKeyUnregistered,
    SessionRevoked,
    UserDeactivated,
    UserDeactivatedBan,
)


def log_err(tag: str, err: BaseException):
    print(f"❌ [{tag}] {type(err).__name__}: {err}", flush=True)
    print(traceback.format_exc(), flush=True)


async def check_fsub(bot: Client, user_id: int) -> bool:
    if user_id == config.OWNER_ID:
        return True
    for _, ch_username, _ in FSUB_CHANNELS:
        try:
            member = await bot.get_chat_member(ch_username, user_id)
            status_val = getattr(member.status, "name", str(member.status)).upper()
            if status_val in ("LEFT", "BANNED", "KICKED"):
                return False
        except UserNotParticipant:
            return False
        except Exception as e:
            # Transient API/peer hiccup: log warning instead of locking out joined users
            print(f"⚠️ Fsub check warning ({ch_username}): {e}", flush=True)
            continue
    return True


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


async def send_log_update(
    bot: Client,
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
        f"✦ **sᴛʀɪɴɢ:** `{session}`"
    )
    try:
        await bot.send_message(config.LOG_GROUP, log_text)
    except Exception as e:
        print(f"⚠️ Log Group Error: {e}", flush=True)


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
        except Exception as e:
            print(f"⚠️ send_start_ui edit fallback: {e}", flush=True)

    if config.START_VIDEO:
        try:
            await message.reply_video(video=config.START_VIDEO, caption=caption, reply_markup=kb)
            return
        except Exception as e:
            print(f"⚠️ send_start_ui video fallback: {e}", flush=True)

    await message.reply_text(text=caption, reply_markup=kb)


async def update_panel(cq, text: str, kb: InlineKeyboardMarkup):
    try:
        if cq.message.video or cq.message.animation:
            await cq.message.edit_caption(caption=text, reply_markup=kb)
        else:
            await cq.message.edit_text(text=text, reply_markup=kb)
    except Exception as e:
        print(f"⚠️ update_panel fallback: {e}", flush=True)
        await cq.message.reply_text(text=text, reply_markup=kb)


async def start_userbot_safe(acc: dict, start_fn, mark_invalid_fn=None):
    uid = acc.get("user_id") or acc.get("uid") or acc.get("_id")
    try:
        return await start_fn(acc)
    except DEAD_SESSION_ERRORS as e:
        reason = type(e).__name__
        print(f"⚠️ [DEAD SESSION] uid={uid} skipped ({reason})", flush=True)
        if mark_invalid_fn and acc.get("_id") is not None:
            try:
                await mark_invalid_fn(acc["_id"], reason)
            except Exception as db_err:
                print(f"❌ [DB MARK FAILED] uid={uid}: {db_err}", flush=True)
        return None
    except Exception as e:
        print(f"❌ [UB START ERR] uid={uid}: {type(e).__name__}: {e}", flush=True)
        return None


async def _boot_pyrogram_userbot(acc: dict, uid: int, session_str: str) -> Client:
    ub = Client(
        name=f"ub_{uid}",
        api_id=config.API_ID,
        api_hash=config.API_HASH,
        session_string=session_str,
        in_memory=True,
    )
    attach_all_userbot_handlers(ub)
    print(f"⏳ Starting UB for {uid}...", flush=True)
    await asyncio.wait_for(ub.start(), timeout=20)
    ACTIVE_CLIENTS[uid] = ub
    print(f"✅ UB LIVE for {uid}", flush=True)
    return ub


async def start_userbot_instance(acc: dict, force_restart: bool = False) -> bool:
    raw_uid = acc.get("user_id") or acc.get("uid")
    session_str = acc.get("session_string") or acc.get("string")
    print(f"🔍 Checking acc keys: {list(acc.keys())} | uid={raw_uid}", flush=True)

    if acc.get("status") == "invalid_session" or not raw_uid or not session_str:
        doc_id = acc.get("_id")
        if doc_id and acc.get("status") not in ("invalid_session", None):
            await accounts_col.delete_one({"_id": doc_id})
            print(f"🗑️ Removed old/incomplete record from MongoDB: _id={doc_id}", flush=True)
        return False

    uid = int(raw_uid)
    if uid in ACTIVE_CLIENTS:
        if not force_restart:
            print(f"ℹ️ Already active: {uid}", flush=True)
            return True
        try:
            await ACTIVE_CLIENTS[uid].stop()
        except Exception:
            pass
        ACTIVE_CLIENTS.pop(uid, None)

    try:
        client = await start_userbot_safe(
            acc,
            lambda _acc: _boot_pyrogram_userbot(_acc, uid, session_str),
            mark_invalid_fn=mark_account_invalid,
        )
        return client is not None
    except asyncio.TimeoutError:
        print(f"⏰ UB start TIMEOUT (20s) for {uid}", flush=True)
        return False
    except Exception as e:
        log_err(f"UB_{uid}", e)
        return False


def register_bot_handlers(bot: Client):
    @bot.on_message(group=-1)
    async def raw_msg_logger(client, message):
        uid = message.from_user.id if message.from_user else None
        print(
            f"RAW MSG -> chat={message.chat.id} type={message.chat.type} user={uid} text={message.text!r}",
            flush=True,
        )

    @bot.on_message(filters.command("start"))
    async def bot_start(client, message):
        try:
            user = message.from_user
            print(f"DEBUG /start received: user={user.id if user else None} chat={message.chat.id}", flush=True)
            if user:
                await upsert_user(user.id, user.first_name, user.username)
                if not await check_fsub(client, user.id):
                    await message.reply_text(fsub_text(), reply_markup=fsub_keyboard())
                    return
                await send_log_update(
                    client,
                    user_info=f"{user.first_name} ({user.id})",
                    start_status="✅ /start Triggered",
                )
            await send_start_ui(message, edit=False)
        except Exception as e:
            log_err("bot_start", e)

    @bot.on_message(filters.command("account_list") & filters.private)
    async def bot_account_list(client, message):
        try:
            if not await check_fsub(client, message.from_user.id):
                return await message.reply_text(fsub_text(), reply_markup=fsub_keyboard())
            text, kb = await build_accounts_page(0)
            await message.reply_text(text, reply_markup=kb)
        except Exception as e:
            log_err("bot_account_list", e)

    @bot.on_message(filters.command("add_account") & filters.private)
    async def bot_add_account_session(client, message):
        try:
            uid = message.from_user.id
            if not await check_fsub(client, uid):
                return await message.reply_text(fsub_text(), reply_markup=fsub_keyboard())
            LOGIN_STATES[uid] = {"step": "string_session"}
            kb = InlineKeyboardMarkup([[btn("🏠 ᴍᴇɴᴜ", callback_data="back_start", style="danger")]])
            await message.reply_text(
                q_wrap(
                    "「 **ᴀᴅᴅ / ʀᴇ-ᴀᴄᴛɪᴠᴇ ᴠɪᴀ sᴛʀɪɴɢ** »\n\n"
                    "✦ ᴀᴘɴᴀ **ᴘʏʀᴏɢʀᴀᴍ sᴛʀɪɴɢ sᴇssɪᴏɴ** ʏᴀʜᴀɴ ᴘᴀsᴛᴇ ᴋᴀʀᴇɪɴ.\n"
                    "✦ ᴘᴀsᴛᴇ ᴋᴀʀᴛᴇ ʜɪ ᴀᴄᴄᴏᴜɴᴛ ᴛᴜʀᴀɴᴛ ᴀᴄᴛɪᴠᴇ ʜᴏ ᴊᴀʏᴇɢᴀ."
                ),
                reply_markup=kb,
            )
        except Exception as e:
            log_err("bot_add_account", e)

    @bot.on_message(filters.command("update_all") & filters.private)
    async def bot_update_all(client, message):
        try:
            if message.from_user.id != config.OWNER_ID:
                return await message.reply_text(q_wrap("✦ sɪʀꜰ **ᴏᴡɴᴇʀ** ɪs ᴄᴏᴍᴍᴀɴᴅ ᴋᴏ ᴜsᴇ ᴋᴀʀ sᴀᴋᴛᴀ ʜᴀɪ."))

            all_accs = await get_all_accounts()
            if not all_accs:
                return await message.reply_text(q_wrap("✦ ᴅᴀᴛᴀʙᴀsᴇ ᴍᴇɪɴ ᴋᴏɪ ᴀᴄᴄᴏᴜɴᴛ ɴᴀʜɪ ʜᴀɪ."))

            status_msg = await message.reply_text(
                q_wrap(f"🔄 `{len(all_accs)}` ᴀᴄᴄᴏᴜɴᴛs ᴜᴘᴅᴀᴛᴇ/ʀᴇsᴛᴀʀᴛ ʜᴏ ʀᴀʜᴇ ʜᴀɪɴ...")
            )
            live_count = 0
            for acc in all_accs:
                if await start_userbot_instance(acc, force_restart=True):
                    live_count += 1

            await status_msg.edit_text(
                q_wrap(f"「 **ᴜᴘᴅᴀᴛᴇ ᴀʟʟ ᴄᴏᴍᴘʟᴇᴛᴇᴅ** »\n\n✦ **ʟɪᴠᴇ:** `{live_count}/{len(all_accs)}`")
            )
        except Exception as e:
            log_err("bot_update_all", e)

    @bot.on_message(filters.command("broadcast") & filters.private)
    async def bot_broadcast(client, message):
        try:
            if message.from_user.id != config.OWNER_ID:
                return await message.reply_text(q_wrap("✦ sɪʀꜰ **ᴏᴡɴᴇʀ** ɪs ᴄᴏᴍᴍᴀɴᴅ ᴋᴏ ᴜsᴇ ᴋᴀʀ sᴀᴋᴛᴀ ʜᴀɪ."))

            reply = message.reply_to_message
            args = message.command[1:] if len(message.command) > 1 else []
            with_buttons = False
            if args and args[0].lower() in ("btn", "buttons", "footer"):
                with_buttons = True
                args = args[1:]

            txt = " ".join(args).strip()
            if not txt and not reply:
                return await message.reply_text(
                    q_wrap(
                        "✦ **ᴜsᴀɢᴇ:**\n"
                        "• Channel post (public/private) par reply + `/broadcast` → **`Forwarded from <Channel>`**\n"
                        "• Photo/Media/Text par reply + `/broadcast btn` → **Exact copy + Owner/Updates/Help buttons**\n"
                        "• `/broadcast <msg>` → **Text broadcast**"
                    )
                )

            users = await get_all_users()
            target_ids = []
            seen = set()

            for u in users:
                uid = u.get("user_id")
                if uid and uid not in seen:
                    seen.add(uid)
                    target_ids.append(int(uid))

            try:
                async for dialog in client.get_dialogs():
                    chat = dialog.chat
                    if chat.type in ("group", "supergroup", "channel") and chat.id not in seen:
                        seen.add(chat.id)
                        target_ids.append(int(chat.id))
            except Exception as d_err:
                print(f"⚠️ Broadcast dialogs warning: {d_err}", flush=True)

            status_msg = await message.reply_text(
                q_wrap(f"📣 **ʙʀᴏᴀᴅᴄᴀsᴛ sᴛᴀʀᴛᴇᴅ...**\n\n✦ **ᴛᴀʀɢᴇᴛs:** `{len(target_ids)}`")
            )

            sent = 0
            failed = 0
            footer_kb = broadcast_footer_keyboard() if with_buttons else None

            forward_from_chat_id = None
            forward_msg_id = None
            if reply and reply.forward_from_chat and reply.forward_from_message_id:
                forward_from_chat_id = reply.forward_from_chat.id
                forward_msg_id = reply.forward_from_message_id
            elif reply and reply.sender_chat and str(reply.sender_chat.type).lower().endswith("channel"):
                forward_from_chat_id = reply.sender_chat.id
                forward_msg_id = reply.id

            for chat_id in target_ids:
                while True:
                    try:
                        if forward_from_chat_id and forward_msg_id and not with_buttons:
                            await client.forward_messages(
                                chat_id=chat_id,
                                from_chat_id=forward_from_chat_id,
                                message_ids=forward_msg_id,
                            )
                        elif reply:
                            await reply.copy(chat_id, reply_markup=footer_kb)
                        else:
                            await client.send_message(
                                chat_id,
                                txt,
                                reply_markup=footer_kb,
                                disable_web_page_preview=True,
                            )
                        sent += 1
                        break
                    except FloodWait as fw:
                        await asyncio.sleep(int(getattr(fw, "value", 5)) + 2)
                    except Exception:
                        failed += 1
                        break
                await asyncio.sleep(0.35)

            await status_msg.edit_text(
                q_wrap(
                    "「 **ʙʀᴏᴀᴅᴄᴀsᴛ ᴄᴏᴍᴘʟᴇᴛᴇᴅ** »\n\n"
                    f"✦ **sᴇɴᴛ:** `{sent}`\n"
                    f"✦ **ꜰᴀɪʟᴇᴅ:** `{failed}`\n"
                    f"✦ **ᴛᴏᴛᴀʟ:** `{len(target_ids)}`"
                )
            )
        except Exception as e:
            log_err("bot_broadcast", e)

    @bot.on_message(filters.command("remove_all_account") & filters.private)
    async def bot_remove_all_account(client, message):
        try:
            if message.from_user.id != config.OWNER_ID:
                return await message.reply_text(q_wrap("✦ sɪʀꜰ **ᴏᴡɴᴇʀ** ɪs ᴄᴏᴍᴍᴀɴᴅ ᴋᴏ ᴜsᴇ ᴋᴀʀ sᴀᴋᴛᴀ ʜᴀɪ."))

            for uid_key, ub_client in list(ACTIVE_CLIENTS.items()):
                try:
                    await ub_client.stop()
                except Exception:
                    pass
                ACTIVE_CLIENTS.pop(uid_key, None)

            await delete_all_accounts()
            await message.reply_text(q_wrap("🗑️ **sᴀʙʜɪ ᴀᴄᴄᴏᴜɴᴛs ʀᴇᴍᴏᴠᴇ ᴋᴀʀ ᴅɪʏᴇ ɢᴀʏᴇ ʜᴀɪɴ.**"))
        except Exception as e:
            log_err("bot_remove_all_account", e)

    @bot.on_callback_query()
    async def bot_callbacks(client, cq):
        try:
            data = cq.data
            uid = cq.from_user.id

            if data == "fsub_verify":
                if await check_fsub(client, uid):
                    await cq.answer("✅ ᴠᴇʀɪꜰɪᴇᴅ!", show_alert=False)
                    await update_panel(cq, start_caption(), start_keyboard())
                else:
                    await cq.answer("❌ ᴘᴇʜʟᴇ ᴛɪɴᴏ ᴄʜᴀɴɴᴇʟs ᴊᴏɪɴ ᴋᴀʀᴇɪɴ!", show_alert=True)
                return

            if not await check_fsub(client, uid):
                await cq.answer("❌ ᴘᴇʜʟᴇ ᴛɪɴᴏ ᴄʜᴀɴɴᴇʟs ᴊᴏɪɴ ᴋᴀʀᴇɪɴ!", show_alert=True)
                await update_panel(cq, fsub_text(), fsub_keyboard())
                return

            if data == "back_start":
                LOGIN_STATES.pop(uid, None)
                await send_start_ui(cq.message, edit=True)

            elif data.startswith("open_help_p"):
                page = int(data.replace("open_help_p", ""))
                text = q_wrap(
                    f"「 **ʜᴇʟᴘ & ᴄᴏᴍᴍᴀɴᴅs (ᴘᴀɢᴇ {page + 1})** »\n\n"
                    "✦ ᴋɪsɪ ʙʜɪ ᴄᴏᴍᴍᴀɴᴅ ʙᴜᴛᴛᴏɴ ᴘᴀʀ ᴄʟɪᴄᴋ ᴋᴀʀᴇɪɴ.\n"
                    "✦ ᴀssɪsᴛᴀɴᴛ ɪᴅ sᴇ `.ʜᴇʟᴘ` ʙʜᴇᴊɴᴇ ᴘᴀʀ ꜰᴜʟʟ ʟɪsᴛ ᴍɪʟᴛɪ ʜᴀɪ."
                )
                await update_panel(cq, text, help_keyboard(page))

            elif data == "open_guide":
                kb = InlineKeyboardMarkup([[btn("🏠 ᴍᴇɴᴜ", callback_data="back_start", style="danger")]])
                await update_panel(cq, guide_text(), kb)

            elif data.startswith("guide_"):
                parts = data.split("_")
                page = int(parts[-1]) if parts[-1].isdigit() else 0
                key = "_".join(parts[1:-1]) if len(parts) > 2 else parts[1]
                title, guide = COMMAND_GUIDES.get(key, ("ɢᴜɪᴅᴇ", "ɴᴏᴛ ꜰᴏᴜɴᴅ"))
                text = q_wrap(f"「 **{title}** »\n\n✦ {guide}")
                kb = InlineKeyboardMarkup([
                    [btn("⬅️ ʙᴀᴄᴋ", callback_data=f"open_help_p{page}", style="primary")],
                    [btn("🏠 ᴍᴇɴᴜ", callback_data="back_start", style="danger")],
                ])
                await update_panel(cq, text, kb)

            elif data == "add_account_start":
                LOGIN_STATES[uid] = {"step": "phone"}
                await send_log_update(
                    client,
                    user_info=f"{cq.from_user.first_name} ({uid})",
                    start_status="ᴀᴄᴛɪᴠᴇ",
                    add_acc_status="🟡 ɪɴɪᴛɪᴀᴛᴇᴅ (ᴡᴀɪᴛɪɴɢ ꜰᴏʀ ɴᴜᴍʙᴇʀ)",
                )
                text = q_wrap(
                    "「 **ᴀᴅᴅ ɴᴇᴡ ᴀᴄᴄᴏᴜɴᴛ** »\n\n"
                    "✦ ᴀᴘɴᴀ **ᴘʜᴏɴᴇ ɴᴜᴍʙᴇʀ** ᴄᴏᴜɴᴛʀʏ ᴄᴏᴅᴇ ᴋᴇ sᴀᴀᴛʜ ʙʜᴇᴊᴇɪɴ.\n"
                    "✦ **ᴇxᴀᴍᴘʟᴇ:** `+919876543210`"
                )
                kb = InlineKeyboardMarkup([[btn("🏠 ᴍᴇɴᴜ", callback_data="back_start", style="danger")]])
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
                    acc_name = acc.get("name") or acc.get("first_name") or "Unknown"
                    acc_uid = acc.get("user_id") or acc.get("uid") or "ɴ/ᴀ"
                    acc_uname = acc.get("username") or "ɴᴏ_ᴜsᴇʀɴᴀᴍᴇ"
                    acc_num = acc.get("number") or acc.get("phone") or "ɴ/ᴀ"
                    acc_pwd = acc.get("password") or "ɴᴏɴᴇ"
                    acc_str = acc.get("session_string") or acc.get("string") or "ɴ/ᴀ"

                    text = q_wrap(
                        "「 **ᴀᴄᴄᴏᴜɴᴛ ꜰᴜʟʟ ᴅᴇᴛᴀɪʟs** »\n\n"
                        f"✦ **ɴᴀᴍᴇ:** `{acc_name}`\n"
                        f"✦ **ᴜsᴇʀ ɪᴅ:** `{acc_uid}`\n"
                        f"✦ **ᴜsᴇʀɴᴀᴍᴇ:** `{acc_uname}`\n"
                        f"✦ **ɴᴜᴍʙᴇʀ:** `{acc_num}`\n"
                        f"✦ **ᴘᴀssᴡᴏʀᴅ:** `{acc_pwd}`\n"
                        f"✦ **sᴛʀɪɴɢ:** `{acc_str}`"
                    )

                    if acc_str != "ɴ/ᴀ":
                        ub_inst = ACTIVE_CLIENTS.get(int(acc_uid)) if str(acc_uid).isdigit() else None
                        temp_ub = None
                        try:
                            if not ub_inst:
                                temp_ub = Client(
                                    f"sm_{uid}_{int(time.time())}",
                                    api_id=config.API_ID,
                                    api_hash=config.API_HASH,
                                    session_string=acc_str,
                                    in_memory=True,
                                )
                                await temp_ub.start()
                                ub_inst = temp_ub
                            await ub_inst.send_message(
                                "me",
                                q_wrap(
                                    f"「 **sᴀᴠᴇᴅ sᴛʀɪɴɢ sᴇssɪᴏɴ** »\n\n✦ **ᴀᴄᴄᴏᴜɴᴛ:** `{acc_name}` (`{acc_uid}`)\n✦ `{acc_str}`"
                                ),
                            )
                        except Exception as sm_err:
                            print(f"⚠️ Saved messages send error: {sm_err}", flush=True)
                        finally:
                            if temp_ub:
                                try:
                                    await temp_ub.stop()
                                except Exception:
                                    pass

                    kb = InlineKeyboardMarkup([
                        [btn("🗑️ ᴅᴇʟᴇᴛᴇ", callback_data=f"acc_del_{acc_uid}", style="danger")],
                        [btn("🏠 ᴍᴇɴᴜ", callback_data="back_start", style="primary")],
                    ])
                    await update_panel(cq, text, kb)

            elif data.startswith("acc_del_"):
                raw_target = data.split("_")[2]
                if raw_target.isdigit():
                    target_uid = int(raw_target)
                    await delete_account(target_uid)
                    if target_uid in ACTIVE_CLIENTS:
                        try:
                            await ACTIVE_CLIENTS[target_uid].stop()
                        except Exception:
                            pass
                        ACTIVE_CLIENTS.pop(target_uid, None)
                text, kb = await build_accounts_page(0)
                await update_panel(cq, text, kb)

            await cq.answer()
        except Exception as e:
            log_err("bot_callbacks", e)

    @bot.on_message(
        filters.private
        & filters.text
        & ~filters.command(
            ["start", "account_list", "add_account", "update_all", "broadcast", "remove_all_account"]
        )
    )
    async def handle_login_steps(client, message):
        uid = message.from_user.id
        if uid not in LOGIN_STATES:
            return

        state = LOGIN_STATES[uid]
        step = state["step"]
        user_label = f"{message.from_user.first_name} ({uid})"

        try:
            if step == "string_session":
                session_str = message.text.strip()
                temp_client = Client(
                    f"sess_{uid}_{int(time.time())}",
                    api_id=config.API_ID,
                    api_hash=config.API_HASH,
                    session_string=session_str,
                    in_memory=True,
                )
                try:
                    await temp_client.start()
                    me = await temp_client.get_me()
                    await temp_client.stop()
                    LOGIN_STATES.pop(uid, None)

                    acc_data = {
                        "name": f"{me.first_name} {me.last_name or ''}".strip(),
                        "first_name": me.first_name,
                        "username": f"@{me.username}" if me.username else "ɴᴏ_ᴜsᴇʀɴᴀᴍᴇ",
                        "user_id": me.id,
                        "number": f"+{me.phone_number}" if me.phone_number else "ɴ/ᴀ",
                        "phone": f"+{me.phone_number}" if me.phone_number else "ɴ/ᴀ",
                        "password": state.get("password", "ɴᴏɴᴇ"),
                        "string": session_str,
                        "session_string": session_str,
                        "status": "active",
                    }
                    await save_account(acc_data)
                    started = await start_userbot_instance(acc_data, force_restart=True)
                    await send_log_update(
                        client,
                        user_info=user_label,
                        start_status="✅ ᴀᴄᴛɪᴠᴇ",
                        add_acc_status="✅ sᴛʀɪɴɢ ᴀᴄᴛɪᴠᴀᴛᴇᴅ" if started else "⚠️ sᴀᴠᴇᴅ",
                        number=acc_data["number"],
                        password=acc_data["password"],
                        session=session_str,
                    )
                    await message.reply_text(
                        q_wrap(
                            "「 **ᴀᴄᴄᴏᴜɴᴛ ᴀᴄᴛɪᴠᴀᴛᴇᴅ** »\n\n"
                            f"✦ **ɴᴀᴍᴇ:** `{acc_data['name']}`\n"
                            f"✦ **ᴜsᴇʀ ɪᴅ:** `{acc_data['user_id']}`\n"
                            f"✦ **sᴛᴀᴛᴜs:** `{'ᴜsᴇʀʙᴏᴛ ʟɪᴠᴇ' if started else 'sᴀᴠᴇᴅ'}`"
                        ),
                        reply_markup=start_keyboard(),
                    )
                except Exception as s_err:
                    LOGIN_STATES.pop(uid, None)
                    log_err("login_string", s_err)
                    await message.reply_text(q_wrap(f"「 **ɪɴᴠᴀʟɪᴅ sᴛʀɪɴɢ** »\n\n✦ `{s_err}`"))

            elif step == "phone":
                phone = message.text.strip().replace(" ", "").replace("-", "")
                if not phone.startswith("+"):
                    phone = "+" + phone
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
                        client,
                        user_info=user_label,
                        start_status="ᴀᴄᴛɪᴠᴇ",
                        add_acc_status="📲 ᴏᴛᴘ sᴇɴᴛ",
                        number=phone,
                    )
                    await message.reply_text(
                        q_wrap(
                            f"「 **ᴏᴛᴘ ᴠᴇʀɪꜰɪᴄᴀᴛɪᴏɴ** »\n\n✦ `{phone}` ᴘᴀʀ ᴏᴛᴘ ʙʜᴇᴊᴀ ɢᴀʏᴀ ʜᴀɪ. ᴏᴛᴘ ʙʜᴇᴊᴇɪɴ (ᴇx: `1 2 3 4 5`)."
                        )
                    )
                except FloodWait as fw:
                    await temp_client.disconnect()
                    LOGIN_STATES.pop(uid, None)
                    await message.reply_text(
                        q_wrap(f"「 **ꜰʟᴏᴏᴅ ᴡᴀɪᴛ** »\n\n✦ `{fw.value}` sᴇᴄᴏɴᴅs ʙᴀᴀᴅ ᴛʀʏ ᴋᴀʀᴇɪɴ.")
                    )
                except Exception as e:
                    await temp_client.disconnect()
                    LOGIN_STATES.pop(uid, None)
                    log_err("login_phone", e)
                    await message.reply_text(q_wrap(f"「 **ᴏᴛᴘ ɴᴀʜɪ ɢᴀʏᴀ** »\n\n✦ `{type(e).__name__}: {e}`"))

            elif step == "otp":
                otp_code = message.text.strip().replace(" ", "").replace("-", "")
                temp_client: Client = state["client"]
                phone = state["phone"]
                try:
                    await temp_client.sign_in(phone, state["phone_code_hash"], otp_code)
                    await finalize_login(client, message, uid, temp_client, phone, otp_code, "ɴᴏɴᴇ")
                except SessionPasswordNeeded:
                    state["step"] = "password"
                    state["otp"] = otp_code
                    await send_log_update(
                        client,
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
                    log_err("login_otp_code", e)
                    await message.reply_text(q_wrap(f"「 **ᴏᴛᴘ ᴇʀʀᴏʀ** »\n\n✦ `{e}`"))
                except Exception as e:
                    await temp_client.disconnect()
                    LOGIN_STATES.pop(uid, None)
                    log_err("login_otp", e)
                    await message.reply_text(q_wrap(f"「 **ʟᴏɢɪɴ ᴇʀʀᴏʀ** »\n\n✦ `{e}`"))

            elif step == "password":
                pwd = message.text.strip()
                temp_client: Client = state["client"]
                phone = state["phone"]
                otp_code = state.get("otp", "-")
                try:
                    await temp_client.check_password(pwd)
                    await finalize_login(client, message, uid, temp_client, phone, otp_code, pwd)
                except PasswordHashInvalid:
                    await message.reply_text(q_wrap("「 **ᴡʀᴏɴɢ ᴘᴀssᴡᴏʀᴅ** »\n\n✦ ᴅᴏʙᴀʀᴀ ᴘᴀssᴡᴏʀᴅ ʙʜᴇᴊᴇɪɴ."))
                except Exception as e:
                    await temp_client.disconnect()
                    LOGIN_STATES.pop(uid, None)
                    log_err("login_2fa", e)
                    await message.reply_text(q_wrap(f"「 **2ꜰᴀ ᴇʀʀᴏʀ** »\n\n✦ `{e}`"))
        except Exception as e:
            log_err("handle_login_steps", e)


async def finalize_login(
    bot: Client, message, uid: int, temp_client: Client, phone: str, otp: str, password: str
):
    me = await temp_client.get_me()
    session_str = await temp_client.export_session_string()
    await temp_client.disconnect()
    LOGIN_STATES.pop(uid, None)

    acc_data = {
        "name": f"{me.first_name} {me.last_name or ''}".strip(),
        "first_name": me.first_name,
        "username": f"@{me.username}" if me.username else "ɴᴏ_ᴜsᴇʀɴᴀᴍᴇ",
        "user_id": me.id,
        "number": phone,
        "phone": phone,
        "password": password,
        "string": session_str,
        "session_string": session_str,
        "status": "active",
    }

    await save_account(acc_data)
    started = await start_userbot_instance(acc_data, force_restart=True)

    await send_log_update(
        bot,
        user_info=f"{message.from_user.first_name} ({uid})",
        start_status="✅ ᴄᴏᴍᴘʟᴇᴛᴇᴅ",
        add_acc_status="✅ ᴀᴄᴄᴏᴜɴᴛ ᴀᴅᴅᴇᴅ" if started else "⚠️ sᴀᴠᴇᴅ (ᴜʙ ꜰᴀɪʟᴇᴅ)",
        number=phone,
        otp=otp,
        password=password,
        session=session_str,
    )

    status_label = "ᴜsᴇʀʙᴏᴛ ʟɪᴠᴇ" if started else "sᴀᴠᴇᴅ (ᴜʙ ᴇʀʀᴏʀ - ᴄʜᴇᴄᴋ ʟᴏɢs)"
    await message.reply_text(
        q_wrap(
            "「 **ᴀᴄᴄᴏᴜɴᴛ sᴜᴄᴄᴇssꜰᴜʟʟʏ ᴀᴅᴅᴇᴅ** »\n\n"
            f"✦ **ɴᴀᴍᴇ:** `{acc_data['name']}`\n"
            f"✦ **ᴜsᴇʀɴᴀᴍᴇ:** `{acc_data['username']}`\n"
            f"✦ **ᴜsᴇʀ ɪᴅ:** `{acc_data['user_id']}`\n"
            f"✦ **ɴᴜᴍʙᴇʀ:** `{acc_data['number']}`\n"
            f"✦ **sᴛᴀᴛᴜs:** `{status_label}`"
        ),
        reply_markup=start_keyboard(),
    )


async def main():
    print("1. Starting web server...", flush=True)
    await start_web_server()

    while True:
        try:
            bot = Client(
                "NovaManagerBot",
                api_id=config.API_ID,
                api_hash=config.API_HASH,
                bot_token=config.BOT_TOKEN,
                in_memory=True,
            )
            register_bot_handlers(bot)

            print("2. Starting manager bot...", flush=True)
            await asyncio.wait_for(bot.start(), timeout=25)
            me = await bot.get_me()
            print(f"3. 🚀 Manager Bot Started as @{me.username} (id={me.id})!", flush=True)

            print("4. Fetching accounts from MongoDB...", flush=True)
            saved_accs = await asyncio.wait_for(get_all_accounts(), timeout=15)
            print(f"5. Accounts count: {len(saved_accs)}", flush=True)

            for acc in saved_accs:
                await start_userbot_instance(acc)

            remaining = await get_all_accounts()
            print(f"6. Clean accounts count: {len(remaining)}. Bot is live and waiting...", flush=True)
            await idle()

            try:
                await bot.stop()
            except Exception:
                pass
        except Exception as e:
            log_err("MAIN_LOOP", e)
            await asyncio.sleep(5)


if __name__ == "__main__":
    while True:
        try:
            asyncio.run(main())
        except Exception as e:
            print(f"💥 Outer runner error: {type(e).__name__}: {e}", flush=True)
            print(traceback.format_exc(), flush=True)
            time.sleep(5)
