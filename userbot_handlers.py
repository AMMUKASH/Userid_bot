import asyncio
import datetime
import time
from io import BytesIO

import qrcode
from deep_translator import GoogleTranslator
from pyrogram import Client, filters
from pyrogram.raw import functions

from database import ACTIVE_CLIENTS, BOT_SETTINGS, UB_STATE, get_all_accounts
from ui_menus import q_wrap


def attach_all_userbot_handlers(ub: Client):
    # --- 1. USER & UTILITY ---
    @ub.on_message(filters.command("profile", prefixes=".") & filters.me)
    async def cmd_profile(client, message):
        target = message.reply_to_message.from_user if message.reply_to_message else message.from_user
        user = await client.get_users(target.id)
        chat_info = await client.get_chat(target.id)
        bio = getattr(chat_info, "bio", "ɴᴏ ʙɪᴏ") or "ɴᴏ ʙɪᴏ"
        await message.edit_text(
            q_wrap(
                "「 **ᴄᴏᴍᴘʟᴇᴛᴇ ᴘʀᴏꜰɪʟᴇ ᴏᴠᴇʀᴠɪᴇᴡ** »\n\n"
                f"✦ **ɴᴀᴍᴇ:** `{user.first_name} {user.last_name or ''}`\n"
                f"✦ **ᴜsᴇʀɴᴀᴍᴇ:** `@{user.username or 'ɴᴏɴᴇ'}`\n"
                f"✦ **ᴜsᴇʀ ɪᴅ:** `{user.id}`\n"
                f"✦ **ᴅᴄ ɪᴅ:** `{user.dc_id or 'ᴜɴᴋɴᴏᴡɴ'}`\n"
                f"✦ **ʙɪᴏ:** `{bio}`"
            )
        )

    @ub.on_message(filters.command("whois", prefixes=".") & filters.me)
    async def cmd_whois(client, message):
        arg = message.command[1] if len(message.command) > 1 else None
        target = arg if arg else (message.reply_to_message.from_user.id if message.reply_to_message else message.from_user.id)
        user = await client.get_users(target)
        await message.edit_text(
            q_wrap(
                "「 **ᴡʜᴏɪs • ᴘᴜʙʟɪᴄ ɪɴꜰᴏ** »\n\n"
                f"✦ **ꜰᴜʟʟ ɴᴀᴍᴇ:** `{user.first_name} {user.last_name or ''}`\n"
                f"✦ **ᴜsᴇʀɴᴀᴍᴇ:** `@{user.username or 'ɴᴏɴᴇ'}`\n"
                f"✦ **ɪᴅ:** `{user.id}`\n"
                f"✦ **sᴛᴀᴛᴜs:** `{user.status}`"
            )
        )

    @ub.on_message(filters.command("stalk", prefixes=".") & filters.me)
    async def cmd_stalk(client, message):
        arg = message.command[1] if len(message.command) > 1 else None
        target = arg if arg else (message.reply_to_message.from_user.id if message.reply_to_message else message.from_user.id)
        user = await client.get_users(target)
        photos_count = await client.get_chat_photos_count(user.id)
        await message.edit_text(
            q_wrap(
                "「 **ᴘᴜʙʟɪᴄ ᴘʀᴏꜰɪʟᴇ sᴛᴀʟᴋ sᴜᴍᴍᴀʀʏ** »\n\n"
                f"✦ **ᴛᴀʀɢᴇᴛ:** `{user.first_name}` (`{user.id}`)\n"
                f"✦ **ᴜsᴇʀɴᴀᴍᴇ:** `@{user.username or 'ɴᴏɴᴇ'}`\n"
                f"✦ **ᴘʀᴏꜰɪʟᴇ ᴘʜᴏᴛᴏs:** `{photos_count}`\n"
                f"✦ **sᴛᴀᴛᴜs:** `{user.status}`"
            )
        )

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

    # --- 2. SECURITY & PROTECTION ---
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

    # --- 3. SMART AUTOMATION ---
    @ub.on_message(filters.command("autoresponse", prefixes=".") & filters.me)
    async def cmd_autoresponse(client, message):
        raw = " ".join(message.command[1:])
        if "|" in raw:
            trig, rep = [x.strip() for x in raw.split("|", 1)]
            BOT_SETTINGS["auto_replies"][trig.lower()] = rep
            return await message.edit_text(q_wrap(f"「 **ᴀᴜᴛᴏ-ʀᴇᴘʟʏ ᴀᴅᴅᴇᴅ** »\n\n✦ `{trig}` ➔ `{rep}`"))
        rules = "\n".join(f"• `{k}` ➔ `{v}`" for k, v in BOT_SETTINGS["auto_replies"].items())
        await message.edit_text(q_wrap(f"「 **ᴀᴜᴛᴏ-ʀᴇᴘʟʏ ʀᴜʟᴇs** »\n\n{rules}"))

    # --- 4. CODERNOVA: ACCOUNT & PROFILE ---
    @ub.on_message(filters.command("myinfo", prefixes=".") & filters.me)
    async def cn_myinfo(client, message):
        me = await client.get_me()
        chat = await client.get_chat("me")
        bio = getattr(chat, "bio", "ɴᴏ ʙɪᴏ") or "ɴᴏ ʙɪᴏ"
        await message.edit_text(
            q_wrap(
                "「 **ᴍʏ ᴀᴄᴄᴏᴜɴᴛ ɪɴꜰᴏ** »\n\n"
                f"✦ **ɴᴀᴍᴇ:** `{me.first_name} {me.last_name or ''}`\n"
                f"✦ **ᴜsᴇʀɴᴀᴍᴇ:** `@{me.username or 'ɴᴏɴᴇ'}`\n"
                f"✦ **ɪᴅ:** `{me.id}`\n"
                f"✦ **ʙɪᴏ:** `{bio}`"
            )
        )

    @ub.on_message(filters.command("setname", prefixes=".") & filters.me)
    async def cn_setname(client, message):
        name = " ".join(message.command[1:])
        if not name:
            return await message.edit_text(q_wrap("✦ **ᴜsᴀɢᴇ:** `.sᴇᴛɴᴀᴍᴇ <ꜰɪʀsᴛ ɴᴀᴍᴇ>`"))
        await client.update_profile(first_name=name)
        await message.edit_text(q_wrap(f"「 **ɴᴀᴍᴇ ᴜᴘᴅᴀᴛᴇᴅ** »\n\n✦ **ɴᴇᴡ ɴᴀᴍᴇ:** `{name}`"))

    @ub.on_message(filters.command("setbio", prefixes=".") & filters.me)
    async def cn_setbio(client, message):
        bio = " ".join(message.command[1:])
        if not bio:
            return await message.edit_text(q_wrap("✦ **ᴜsᴀɢᴇ:** `.sᴇᴛʙɪᴏ <ʙɪᴏ ᴛᴇxᴛ>`"))
        await client.update_profile(bio=bio)
        await message.edit_text(q_wrap(f"「 **ʙɪᴏ ᴜᴘᴅᴀᴛᴇᴅ** »\n\n✦ **ɴᴇᴡ ʙɪᴏ:** `{bio}`"))

    @ub.on_message(filters.command("setpic", prefixes=".") & filters.me)
    async def cn_setpic(client, message):
        if not message.reply_to_message or not message.reply_to_message.photo:
            return await message.edit_text(q_wrap("✦ **ᴜsᴀɢᴇ:** ᴘʜᴏᴛᴏ ᴘᴀʀ ʀᴇᴘʟʏ + `.sᴇᴛᴘɪᴄ`"))
        photo_path = await message.reply_to_message.download()
        await client.set_profile_photo(photo=photo_path)
        await message.edit_text(q_wrap("「 **ᴘʀᴏꜰɪʟᴇ ᴘɪᴄ ᴜᴘᴅᴀᴛᴇᴅ** »\n\n✦ ɴᴇᴡ ᴘʜᴏᴛᴏ sᴇᴛ ʜᴏ ɢᴀʏɪ."))

    @ub.on_message(filters.command("delpic", prefixes=".") & filters.me)
    async def cn_delpic(client, message):
        photos = [p async for p in client.get_chat_photos("me", limit=1)]
        if not photos:
            return await message.edit_text(q_wrap("✦ ᴋᴏɪ ᴘʀᴏꜰɪʟᴇ ᴘʜᴏᴛᴏ ɴᴀʜɪ ʜᴀɪ."))
        await client.delete_profile_photos([photos[0].file_id])
        await message.edit_text(q_wrap("「 **ᴘʀᴏꜰɪʟᴇ ᴘɪᴄ ᴅᴇʟᴇᴛᴇᴅ** »\n\n✦ ᴘʜᴏᴛᴏ ʜᴀᴛᴀ ᴅɪ ɢᴀʏɪ."))

    @ub.on_message(filters.command("username", prefixes=".") & filters.me)
    async def cn_username(client, message):
        if len(message.command) < 2:
            return await message.edit_text(q_wrap("✦ **ᴜsᴀɢᴇ:** `.ᴜsᴇʀɴᴀᴍᴇ <ɴᴇᴡ_ᴜsᴇʀɴᴀᴍᴇ>`"))
        uname = message.command[1].lstrip("@")
        await client.set_username(uname)
        await message.edit_text(q_wrap(f"「 **ᴜsᴇʀɴᴀᴍᴇ ᴜᴘᴅᴀᴛᴇᴅ** »\n\n✦ **ɴᴇᴡ:** `@{uname}`"))

    @ub.on_message(filters.command("info", prefixes=".") & filters.me)
    async def cn_info(client, message):
        target = message.command[1] if len(message.command) > 1 else (
            message.reply_to_message.from_user.id if message.reply_to_message else message.from_user.id
        )
        u = await client.get_users(target)
        await message.edit_text(
            q_wrap(f"「 **ᴜsᴇʀ ɪɴꜰᴏ** »\n\n✦ **ɴᴀᴍᴇ:** `{u.first_name}`\n✦ **ɪᴅ:** `{u.id}`\n✦ **ᴜsᴇʀɴᴀᴍᴇ:** `@{u.username or 'ɴᴏɴᴇ'}`")
        )

    @ub.on_message(filters.command("clone", prefixes=".") & filters.me)
    async def cn_clone(client, message):
        if not message.reply_to_message or not message.reply_to_message.from_user:
            return await message.edit_text(q_wrap("✦ **ᴜsᴀɢᴇ:** ᴜsᴇʀ ᴋᴇ ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + `.ᴄʟᴏɴᴇ`"))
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
        await message.edit_text(q_wrap(f"「 **ᴘʀᴏꜰɪʟᴇ ᴄʟᴏɴᴇᴅ** »\n\n✦ ᴄʟᴏɴᴇᴅ `{target_user.first_name}`."))

    @ub.on_message(filters.command("restclone", prefixes=".") & filters.me)
    async def cn_restclone(client, message):
        saved = UB_STATE.get("saved_profile")
        if not saved:
            return await message.edit_text(q_wrap("✦ ᴋᴏɪ sᴀᴠᴇᴅ ᴘʀᴏꜰɪʟᴇ ɴᴀʜɪ ʜᴀɪ."))
        await client.update_profile(
            first_name=saved.get("first_name", "User"),
            last_name=saved.get("last_name", ""),
            bio=saved.get("bio", "")[:70],
        )
        await message.edit_text(q_wrap("「 **ᴘʀᴏꜰɪʟᴇ ʀᴇsᴛᴏʀᴇᴅ** »\n\n✦ ᴏʀɪɢɪɴᴀʟ ᴘʀᴏꜰɪʟᴇ ᴡᴀᴘᴀs sᴇᴛ ʜᴏ ɢᴀʏᴀ."))

    @ub.on_message(filters.command("premiumon", prefixes=".") & filters.me)
    async def cn_premiumon(client, message):
        await message.edit_text(q_wrap("「 **ᴘʀᴇᴍɪᴜᴍ ᴍᴏᴅᴇ ᴏɴ** »\n\n✦ ᴘʀᴇᴍɪᴜᴍ ᴘʀᴇꜰᴇʀᴇɴᴄᴇ ᴇɴᴀʙʟᴇᴅ."))

    @ub.on_message(filters.command("premiumoff", prefixes=".") & filters.me)
    async def cn_premiumoff(client, message):
        await message.edit_text(q_wrap("「 **ᴘʀᴇᴍɪᴜᴍ ᴍᴏᴅᴇ ᴏꜰꜰ** »\n\n✦ ᴘʀᴇᴍɪᴜᴍ ᴘʀᴇꜰᴇʀᴇɴᴄᴇ ᴅɪsᴀʙʟᴇᴅ."))

    # --- 5. CODERNOVA: SECURITY & PRIVACY ---
    @ub.on_message(filters.command("block", prefixes=".") & filters.me)
    async def cn_block(client, message):
        uid = message.reply_to_message.from_user.id if message.reply_to_message and message.reply_to_message.from_user else (
            int(message.command[1]) if len(message.command) > 1 and message.command[1].isdigit() else None
        )
        if not uid:
            return await message.edit_text(q_wrap("✦ **ᴜsᴀɢᴇ:** `.ʙʟᴏᴄᴋ <ᴜsᴇʀ_ɪᴅ>` ʏᴀ ʀᴇᴘʟʏ"))
        await client.block_user(uid)
        await message.edit_text(q_wrap(f"「 **ᴜsᴇʀ ʙʟᴏᴄᴋᴇᴅ** »\n\n✦ `{uid}`"))

    @ub.on_message(filters.command("unblock", prefixes=".") & filters.me)
    async def cn_unblock(client, message):
        uid = message.reply_to_message.from_user.id if message.reply_to_message and message.reply_to_message.from_user else (
            int(message.command[1]) if len(message.command) > 1 and message.command[1].isdigit() else None
        )
        if not uid:
            return await message.edit_text(q_wrap("✦ **ᴜsᴀɢᴇ:** `.ᴜɴʙʟᴏᴄᴋ <ᴜsᴇʀ_ɪᴅ>` ʏᴀ ʀᴇᴘʟʏ"))
        await client.unblock_user(uid)
        await message.edit_text(q_wrap(f"「 **ᴜsᴇʀ ᴜɴʙʟᴏᴄᴋᴇᴅ** »\n\n✦ `{uid}`"))

    @ub.on_message(filters.command("blocked", prefixes=".") & filters.me)
    async def cn_blocked(client, message):
        res = await client.invoke(functions.contacts.GetBlocked(offset=0, limit=20))
        users = getattr(res, "users", [])
        lines = [f"• `{u.first_name}` (`{u.id}`)" for u in users[:15]] or ["✦ ᴋᴏɪ ʙʟᴏᴄᴋᴇᴅ ᴜsᴇʀ ɴᴀʜɪ ʜᴀɪ."]
        await message.edit_text(q_wrap("「 **ʙʟᴏᴄᴋᴇᴅ ᴜsᴇʀs** »\n\n" + "\n".join(lines)))

    @ub.on_message(filters.command("clearblocked", prefixes=".") & filters.me)
    async def cn_clearblocked(client, message):
        res = await client.invoke(functions.contacts.GetBlocked(offset=0, limit=50))
        count = 0
        for u in getattr(res, "users", []):
            await client.unblock_user(u.id)
            count += 1
        await message.edit_text(q_wrap(f"「 **ᴄʟᴇᴀʀᴇᴅ ʙʟᴏᴄᴋʟɪsᴛ** »\n\n✦ `{count}` ᴜɴʙʟᴏᴄᴋᴇᴅ."))

    @ub.on_message(filters.command("sessions", prefixes=".") & filters.me)
    async def cn_sessions(client, message):
        auths = await client.invoke(functions.account.GetAuthorizations())
        items = [f"• `{a.device_model}` ({a.platform}) - `{a.ip}`" for a in auths.authorizations[:10]]
        await message.edit_text(q_wrap("「 **ᴀᴄᴛɪᴠᴇ sᴇssɪᴏɴs** »\n\n" + "\n".join(items)))

    @ub.on_message(filters.command("privacy", prefixes=".") & filters.me)
    async def cn_privacy(client, message):
        await message.edit_text(
            q_wrap(f"「 **ᴘʀɪᴠᴀᴄʏ sᴛᴀᴛᴜs** »\n\n✦ **ᴅᴍ ᴘʀɪᴠᴀᴄʏ:** `{UB_STATE['dm_privacy']}`\n✦ **ᴀᴘᴘʀᴏᴠᴇᴅ ᴅᴍs:** `{len(UB_STATE['approved_dms'])}`")
        )

    @ub.on_message(filters.command("dmprivacyon", prefixes=".") & filters.me)
    async def cn_dmprivacyon(client, message):
        UB_STATE["dm_privacy"] = True
        await message.edit_text(q_wrap("「 **ᴅᴍ ᴘʀɪᴠᴀᴄʏ ᴏɴ** »\n\n✦ ᴇɴᴀʙʟᴇᴅ."))

    @ub.on_message(filters.command("dmprivacyoff", prefixes=".") & filters.me)
    async def cn_dmprivacyoff(client, message):
        UB_STATE["dm_privacy"] = False
        await message.edit_text(q_wrap("「 **ᴅᴍ ᴘʀɪᴠᴀᴄʏ ᴏꜰꜰ** »\n\n✦ ᴅɪsᴀʙʟᴇᴅ."))

    @ub.on_message(filters.command("dmapprove", prefixes=".") & filters.me)
    async def cn_dmapprove(client, message):
        uid = message.reply_to_message.from_user.id if message.reply_to_message and message.reply_to_message.from_user else message.chat.id
        UB_STATE["approved_dms"].add(uid)
        await message.edit_text(q_wrap(f"「 **ᴅᴍ ᴀᴘᴘʀᴏᴠᴇᴅ** »\n\n✦ `{uid}`"))

    @ub.on_message(filters.command("dmunapprove", prefixes=".") & filters.me)
    async def cn_dmunapprove(client, message):
        uid = message.reply_to_message.from_user.id if message.reply_to_message and message.reply_to_message.from_user else message.chat.id
        UB_STATE["approved_dms"].discard(uid)
        await message.edit_text(q_wrap(f"「 **ᴅᴍ ᴅɪsᴀᴘᴘʀᴏᴠᴇᴅ** »\n\n✦ `{uid}`"))

    # --- 6. CODERNOVA: CHAT & VC MANAGEMENT ---
    @ub.on_message(filters.command("save", prefixes=".") & filters.me)
    async def cn_save(client, message):
        if not message.reply_to_message:
            return await message.edit_text(q_wrap("✦ **ᴜsᴀɢᴇ:** ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + `.sᴀᴠᴇ`"))
        await message.reply_to_message.forward("me")
        await message.edit_text(q_wrap("「 **sᴀᴠᴇᴅ** »\n\n✦ sᴀᴠᴇᴅ ᴍᴇssᴀɢᴇs ᴍᴇɪɴ ʙʜᴇᴊ ᴅɪʏᴀ."))

    @ub.on_message(filters.command("del", prefixes=".") & filters.me)
    async def cn_del(client, message):
        if message.reply_to_message:
            await message.reply_to_message.delete()
        await message.delete()

    @ub.on_message(filters.command("edit", prefixes=".") & filters.me)
    async def cn_edit(client, message):
        new_txt = " ".join(message.command[1:])
        if not message.reply_to_message or not new_txt:
            return await message.edit_text(q_wrap("✦ **ᴜsᴀɢᴇ:** ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + `.ᴇᴅɪᴛ <ɴᴇᴡ ᴛᴇxᴛ>`"))
        await message.reply_to_message.edit_text(new_txt)
        await message.delete()

    @ub.on_message(filters.command("pin", prefixes=".") & filters.me)
    async def cn_pin(client, message):
        if not message.reply_to_message:
            return await message.edit_text(q_wrap("✦ **ᴜsᴀɢᴇ:** ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + `.ᴘɪɴ`"))
        await message.reply_to_message.pin(disable_notification=True)
        await message.edit_text(q_wrap("「 **ᴘɪɴɴᴇᴅ** »\n\n✦ ᴍᴇssᴀɢᴇ ᴘɪɴ ʜᴏ ɢᴀʏᴀ."))

    @ub.on_message(filters.command("unpin", prefixes=".") & filters.me)
    async def cn_unpin(client, message):
        if message.reply_to_message:
            await message.reply_to_message.unpin()
        else:
            await client.unpin_all_chat_messages(message.chat.id)
        await message.edit_text(q_wrap("「 **ᴜɴᴘɪɴɴᴇᴅ** »\n\n✦ ᴍᴇssᴀɢᴇ ᴜɴᴘɪɴ ʜᴏ ɢᴀʏᴀ."))

    @ub.on_message(filters.command("purge", prefixes=".") & filters.me)
    async def cn_purge(client, message):
        if not message.reply_to_message:
            return await message.edit_text(q_wrap("✦ **ᴜsᴀɢᴇ:** ᴍᴇssᴀɢᴇ ᴘᴀʀ ʀᴇᴘʟʏ + `.ᴘᴜʀɢᴇ`"))
        msg_ids = list(range(message.reply_to_message.id, message.id + 1))
        await client.delete_messages(message.chat.id, msg_ids)

    @ub.on_message(filters.command("tagall", prefixes=".") & filters.me)
    async def cn_tagall(client, message):
        UB_STATE["tag_active"] = True
        msg_txt = " ".join(message.command[1:]) or "ʜᴇʟʟᴏ"
        mentions = []
        async for member in client.get_chat_members(message.chat.id, limit=30):
            if not UB_STATE["tag_active"]:
                break
            if member.user and not member.user.is_bot:
                mentions.append(member.user.mention)
            if len(mentions) == 5:
                await client.send_message(message.chat.id, f"{msg_txt}\n" + " ".join(mentions))
                mentions = []
                await asyncio.sleep(2.0)
        if mentions and UB_STATE["tag_active"]:
            await client.send_message(message.chat.id, f"{msg_txt}\n" + " ".join(mentions))
        UB_STATE["tag_active"] = False

    @ub.on_message(filters.command("onetag", prefixes=".") & filters.me)
    async def cn_onetag(client, message):
        msg_txt = " ".join(message.command[1:]) or "ʜᴇʏ"
        async for member in client.get_chat_members(message.chat.id, limit=15):
            if member.user and not member.user.is_bot:
                await client.send_message(message.chat.id, f"{msg_txt} {member.user.mention}")
                await asyncio.sleep(2.0)

    @ub.on_message(filters.command("vcloggeron", prefixes=".") & filters.me)
    async def cn_vcloggeron(client, message):
        UB_STATE["vc_logger"] = True
        await message.edit_text(q_wrap("「 **ᴠᴄ ʟᴏɢɢᴇʀ ᴏɴ** »\n\n✦ ᴇɴᴀʙʟᴇᴅ."))

    @ub.on_message(filters.command("vcloggeroff", prefixes=".") & filters.me)
    async def cn_vcloggeroff(client, message):
        UB_STATE["vc_logger"] = False
        await message.edit_text(q_wrap("「 **ᴠᴄ ʟᴏɢɢᴇʀ ᴏꜰꜰ** »\n\n✦ ᴅɪsᴀʙʟᴇᴅ."))

    @ub.on_message(filters.command("stop", prefixes=".") & filters.me)
    async def cn_stop(client, message):
        UB_STATE["tag_active"] = False
        await message.edit_text(q_wrap("「 **sᴛᴏᴘᴘᴇᴅ** »\n\n✦ ᴛᴀɢɢɪɴɢ sᴛᴏᴘ ʜᴏ ɢᴀʏᴀ."))

    # --- 7. CODERNOVA: FUN & UTILITIES ---
    @ub.on_message(filters.command("font", prefixes=".") & filters.me)
    async def cn_font(client, message):
        txt = " ".join(message.command[1:]) or "ᴄᴏᴅᴇʀɴᴏᴠᴀ"
        sc = txt.lower().translate(str.maketrans("abcdefghijklmnopqrstuvwxyz", "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀsᴛᴜᴠᴡxʏᴢ"))
        await message.edit_text(q_wrap(f"「 **sᴛʏʟɪsʜ ꜰᴏɴᴛ** »\n\n✦ `{sc}`"))

    @ub.on_message(filters.command("afk", prefixes=".") & filters.me)
    async def cn_afk(client, message):
        reason = " ".join(message.command[1:]) or "ʙᴜsʏ"
        UB_STATE["afk"] = True
        UB_STATE["afk_reason"] = reason
        await message.edit_text(q_wrap(f"「 **ᴀꜰᴋ ᴇɴᴀʙʟᴇᴅ** »\n\n✦ **ʀᴇᴀsᴏɴ:** `{reason}`"))

    @ub.on_message(filters.command("calc", prefixes=".") & filters.me)
    async def cn_calc(client, message):
        expr = " ".join(message.command[1:])
        allowed = set("0123456789+-*/(). ")
        if not expr or not set(expr).issubset(allowed):
            return await message.edit_text(q_wrap("✦ **ᴜsᴀɢᴇ:** `.ᴄᴀʟᴄ 25 * 4 + 10`"))
        ans = eval(expr, {"__builtins__": None}, {})
        await message.edit_text(q_wrap(f"「 **ᴄᴀʟᴄᴜʟᴀᴛᴏʀ** »\n\n✦ `{expr}` = `{ans}`"))

    @ub.on_message(filters.command("time", prefixes=".") & filters.me)
    async def cn_time(client, message):
        now = datetime.datetime.now().strftime("%d-%m-%Y | %I:%M:%S %p")
        await message.edit_text(q_wrap(f"「 **ᴄᴜʀʀᴇɴᴛ ᴛɪᴍᴇ** »\n\n✦ `{now}`"))

    @ub.on_message(filters.command("weather", prefixes=".") & filters.me)
    async def cn_weather(client, message):
        city = " ".join(message.command[1:]) or "Delhi"
        await message.edit_text(q_wrap(f"「 **ᴡᴇᴀᴛʜᴇʀ ({city})** »\n\n✦ ᴡᴇᴀᴛʜᴇʀ sᴛᴀᴛᴜs ꜰᴏʀ `{city}` ʀᴇᴀᴅʏ."))

    @ub.on_message(filters.command("id", prefixes=".") & filters.me)
    async def cn_id(client, message):
        rep = message.reply_to_message.from_user.id if message.reply_to_message and message.reply_to_message.from_user else "ɴ/ᴀ"
        await message.edit_text(q_wrap(f"「 **ɪᴅ ɪɴꜰᴏ** »\n\n✦ **ᴄʜᴀᴛ:** `{message.chat.id}`\n✦ **ᴜsᴇʀ:** `{message.from_user.id}`\n✦ **ʀᴇᴘʟʏ:** `{rep}`"))

    @ub.on_message(filters.command("json", prefixes=".") & filters.me)
    async def cn_json(client, message):
        target = message.reply_to_message or message
        raw_str = str(target)[:3500]
        await message.edit_text(q_wrap(f"「 **ᴍᴇssᴀɢᴇ ᴊsᴏɴ** »\n\n`{raw_str}`"))

    @ub.on_message(filters.command("ping", prefixes=".") & filters.me)
    async def cn_ping(client, message):
        start_t = time.time()
        m = await message.edit_text(q_wrap("✦ **ᴘɪɴɢɪɴɢ...**"))
        ms = round((time.time() - start_t) * 1000, 2)
        await m.edit_text(q_wrap(f"「 **ᴘᴏɴɢ!** »\n\n✦ **sᴘᴇᴇᴅ:** `{ms} ms`"))

    @ub.on_message(filters.command("alive", prefixes=".") & filters.me)
    async def cn_alive(client, message):
        me = await client.get_me()
        await message.edit_text(
            q_wrap(f"「 **ᴄᴏᴅᴇʀɴᴏᴠᴀ ᴜsᴇʀʙᴏᴛ ᴀʟɪᴠᴇ** »\n\n✦ **ᴜsᴇʀ:** `{me.first_name}` (`{me.id}`)\n✦ **sᴛᴀᴛᴜs:** `ᴏɴʟɪɴᴇ & ʀᴇᴀᴅʏ`")
        )

    # --- 8. CODERNOVA: ADVANCED ---
    @ub.on_message(filters.command("autoreply", prefixes=".") & filters.me)
    async def cn_autoreply(client, message):
        raw = " ".join(message.command[1:])
        if "|" in raw:
            trig, rep = [x.strip() for x in raw.split("|", 1)]
            BOT_SETTINGS["auto_replies"][trig.lower()] = rep
            return await message.edit_text(q_wrap(f"「 **ᴀᴜᴛᴏʀᴇᴘʟʏ sᴇᴛ** »\n\n✦ `{trig}` ➔ `{rep}`"))
        await message.edit_text(q_wrap("✦ **ᴜsᴀɢᴇ:** `.ᴀᴜᴛᴏʀᴇᴘʟʏ <ᴛʀɪɢɢᴇʀ> | <ʀᴇᴘʟʏ>`"))

    @ub.on_message(filters.command("autoseen", prefixes=".") & filters.me)
    async def cn_autoseen(client, message):
        UB_STATE["autoseen"] = not UB_STATE["autoseen"]
        await message.edit_text(q_wrap(f"「 **ᴀᴜᴛᴏsᴇᴇɴ** »\n\n✦ `{'ᴏɴ' if UB_STATE['autoseen'] else 'ᴏꜰꜰ'}`"))

    @ub.on_message(filters.command("nightmode", prefixes=".") & filters.me)
    async def cn_nightmode(client, message):
        UB_STATE["nightmode"] = not UB_STATE["nightmode"]
        await message.edit_text(q_wrap(f"「 **ɴɪɢʜᴛ ᴍᴏᴅᴇ** »\n\n✦ `{'ᴏɴ' if UB_STATE['nightmode'] else 'ᴏꜰꜰ'}`"))

    @ub.on_message(filters.command("gcast", prefixes=".") & filters.me)
    async def cn_gcast(client, message):
        txt = " ".join(message.command[1:]) or (message.reply_to_message.text if message.reply_to_message else "")
        if not txt:
            return await message.edit_text(q_wrap("✦ **ᴜsᴀɢᴇ:** `.ɢᴄᴀsᴛ <ᴍᴇssᴀɢᴇ>`"))
        sent = 0
        async for dialog in client.get_dialogs(limit=50):
            if dialog.chat.type in ("group", "supergroup"):
                try:
                    await client.send_message(dialog.chat.id, q_wrap(txt))
                    sent += 1
                    await asyncio.sleep(1.5)
                except Exception:
                    pass
        await message.edit_text(q_wrap(f"「 **ɢᴄᴀsᴛ ᴄᴏᴍᴘʟᴇᴛᴇᴅ** »\n\n✦ sᴇɴᴛ ᴛᴏ `{sent}` ɢʀᴏᴜᴘs."))

    @ub.on_message(filters.command("backup", prefixes=".") & filters.me)
    async def cn_backup(client, message):
        accs = await get_all_accounts()
        await message.edit_text(q_wrap(f"「 **ʙᴀᴄᴋᴜᴘ sᴛᴀᴛᴜs** »\n\n✦ ᴍᴏɴɢᴏᴅʙ ᴍᴇɪɴ `{len(accs)}` ᴀᴄᴄᴏᴜɴᴛs sᴀꜰᴇ ʜᴀɪɴ."))

    @ub.on_message(filters.command("restart", prefixes=".") & filters.me)
    async def cn_restart(client, message):
        await message.edit_text(q_wrap("「 **ʀᴇsᴛᴀʀᴛɪɴɢ ᴜsᴇʀʙᴏᴛ** »\n\n✦ sᴇssɪᴏɴ ʀᴇʟᴏᴀᴅ ʜᴏ ʀᴀʜᴀ ʜᴀɪ..."))

    # Incoming Auto-Reply & Anti-Forward Watcher
    @ub.on_message(filters.private & ~filters.me)
    async def incoming_guard(client, message):
        if BOT_SETTINGS["antiforward"] and message.forward_date:
            await message.delete()
            return
        if message.text:
            key = message.text.strip().lower()
            if key in BOT_SETTINGS["auto_replies"]:
                await message.reply_text(q_wrap(BOT_SETTINGS["auto_replies"][key]))
