import logging

from pyrogram import filters
from pyrogram.enums import ChatMemberStatus, ParseMode

from buttons import stream_buttons
from database.mongodb import get_chat_settings, update_chat_settings
from music import music_queue
from owner_manager import get_owner_url
from player_ui import now_playing_caption

LOGGER = logging.getLogger(__name__)


async def set_thumbnail_preference(client, chat_id, enabled, stream):
    """Persist the preference and replace the player card with the matching media type."""
    await update_chat_settings(chat_id, "thumbnail_enabled", bool(enabled))

    current = await music_queue.get_current(chat_id)
    old_message = stream.player_messages.get(chat_id)
    if not current or not old_message:
        return

    thumbnail = current.get("thumbnail") if enabled else None
    caption = now_playing_caption(current)
    me = await client.get_me()
    keyboard = stream_buttons(
        chat_id,
        duration=current.get("duration", 0),
        owner_url=current.get("_owner_url") or await get_owner_url(),
        is_live=current.get("is_live", False),
        autoplay_enabled=await music_queue.is_autoplay(chat_id),
        bot_username=me.username,
        thumbnail_enabled=bool(enabled),
    )

    # Telegram cannot convert a text message into a photo (or vice versa) by editing.
    # Send the replacement first, then remove the old card to avoid losing the panel.
    if thumbnail:
        new_message = await client.send_photo(
            chat_id,
            photo=thumbnail,
            caption=caption,
            parse_mode=ParseMode.HTML,
            reply_markup=keyboard,
        )
    else:
        new_message = await client.send_message(
            chat_id,
            text=caption,
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
            reply_markup=keyboard,
        )

    stream.player_messages[chat_id] = new_message
    try:
        await old_message.delete()
    except Exception:
        LOGGER.warning("Could not delete previous player card in %s", chat_id, exc_info=True)


def register_thumbnail_handlers(app, stream):
    @app.on_message(
        filters.command(["thum", "thumbnail"], prefixes=["/", "."]) & filters.group
    )
    async def thumbnail_command(client, message):
        if not message.from_user:
            return

        from .callbacks import is_authorized

        if not await is_authorized(client, message.chat.id, message.from_user.id):
            return await message.reply_text("Only group admins and authorized users can change thumbnail settings.")

        parts = (message.text or "").split(maxsplit=1)
        if len(parts) < 2 or parts[1].strip().lower() not in ("on", "off"):
            settings = await get_chat_settings(message.chat.id) or {}
            current = settings.get("thumbnail_enabled", True)
            return await message.reply_text(
                f"Thumbnail is currently {'ON' if current else 'OFF'}.\n"
                "Use <code>/thum on</code> or <code>/thum off</code>.",
                parse_mode=ParseMode.HTML,
            )

        value = parts[1].strip().lower() == "on"
        try:
            await set_thumbnail_preference(client, message.chat.id, value, stream)
            await message.reply_text(
                f"🖼 Player thumbnail turned {'ON' if value else 'OFF'}."
            )
        except Exception:
            LOGGER.exception("Thumbnail command failed in %s", message.chat.id)
            await message.reply_text("❌ Could not update thumbnail setting. Please try again.")
