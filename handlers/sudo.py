from pyrogram import filters
from pyrogram.enums import ParseMode

from config import MAIN_OWNER_ID
from sudo_manager import add_sudo_user, get_sudo_users, remove_sudo_user


def register_sudo_handlers(app):
    async def owner_only(message):
        return bool(message.from_user and int(message.from_user.id) == int(MAIN_OWNER_ID))

    async def target_id(client, message, argument):
        if message.reply_to_message and message.reply_to_message.from_user:
            return int(message.reply_to_message.from_user.id)
        value = (argument or "").strip()
        try:
            if value.startswith("@"):
                user = await client.get_users(value)
                return int(user.id)
            return int(value)
        except Exception:
            return None

    @app.on_message(filters.command("addsudo"))
    async def add_sudo_command(client, message):
        if not await owner_only(message):
            return await message.reply_text("❌ Only the main owner can add SUDO users.")
        parts = (message.text or "").split(maxsplit=1)
        uid = await target_id(client, message, parts[1] if len(parts) > 1 else "")
        if not uid:
            return await message.reply_text(
                "Reply to a user's message with /addsudo, or use /addsudo USER_ID."
            )
        if uid == int(MAIN_OWNER_ID):
            return await message.reply_text("👑 The main owner already has full access.")
        if not await add_sudo_user(uid):
            return await message.reply_text("❌ Could not add this SUDO user.")
        await message.reply_text(f"✅ Added SUDO user: <code>{uid}</code>", parse_mode=ParseMode.HTML)

    @app.on_message(filters.command("delsudo"))
    async def del_sudo_command(client, message):
        if not await owner_only(message):
            return await message.reply_text("❌ Only the main owner can remove SUDO users.")
        parts = (message.text or "").split(maxsplit=1)
        uid = await target_id(message, parts[1] if len(parts) > 1 else "")
        if not uid:
            return await message.reply_text(
                "Reply to a user's message with /delsudo, or use /delsudo USER_ID."
            )
        if uid == int(MAIN_OWNER_ID):
            return await message.reply_text("❌ The main owner cannot be removed.")
        await remove_sudo_user(uid)
        await message.reply_text(f"✅ Removed SUDO access for: <code>{uid}</code>", parse_mode=ParseMode.HTML)

    @app.on_message(filters.command(["sudolist", "listsudo"]))
    async def sudo_list_command(client, message):
        if not message.from_user or not await owner_only(message):
            return await message.reply_text("❌ Only the main owner can view the SUDO list.")
        users = await get_sudo_users()
        lines = [
            "👑 <b>OWNER</b>",
            f"• <code>{MAIN_OWNER_ID}</code>",
            "",
            f"🛡 <b>SUDO USERS ({len(users)})</b>",
        ]
        lines.extend(f"• <code>{uid}</code>" for uid in users)
        if not users:
            lines.append("• No additional SUDO users.")
        await message.reply_text("\n".join(lines), parse_mode=ParseMode.HTML)
