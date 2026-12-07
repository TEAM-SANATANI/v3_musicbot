import logging
from html import escape

from pyrogram import filters
from pyrogram.enums import ChatMemberStatus

from config import OWNER_ID, WELCOME_IMAGE, OWNER_WELCOME_IMAGE, START_IMAGE, SUPPORT_CHAT, SUPPORT_CHANNEL
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from database.clone_db import get_clone_by_bot_id
from owner_manager import get_owner_url
from player_ui import stylize

LOGGER = logging.getLogger(__name__)


def is_new_member(member):
    """Return True when the update represents a real join/rejoin."""
    old_member = member.old_chat_member
    new_member = member.new_chat_member

    if not new_member or not new_member.user or new_member.user.is_bot:
        return False

    old_status = old_member.status if old_member else None
    new_status = new_member.status

    active_statuses = {
        ChatMemberStatus.MEMBER,
        ChatMemberStatus.ADMINISTRATOR,
        ChatMemberStatus.OWNER,
    }

    if new_status == ChatMemberStatus.RESTRICTED:
        return bool(
            new_member.is_member
            and (
                old_status not in active_statuses
                and (
                    old_status != ChatMemberStatus.RESTRICTED
                    or not old_member.is_member
                )
            )
        )

    return (
        new_status in active_statuses
        and old_status not in active_statuses
        and (
            old_status != ChatMemberStatus.RESTRICTED
            or not old_member.is_member
        )
    )


def get_welcome_text(user, chat):
    name = escape(user.first_name or "User")
    mention = f'<a href="tg://user?id={user.id}">{name}</a>'
    group = escape(chat.title or "this group")

    return (
        f"👑 <b>{stylize('OWNER HAS ARRIVED!')}</b>\n\n"
        f"Welcome our Owner {mention}!\n"
        f"✨ The creator has joined <b>{group}</b>.\n\n"
        f"❤️ <b>{stylize('Special Owner Welcome!')}</b>"
    )


def register_welcome_handlers(app):
    # Pyrogram processes only the first matching handler in each group.
    # The normal welcome handler uses group 0, so owner welcome must use group 1.
    @app.on_chat_member_updated(filters.group, group=1)
    async def welcome_owner(client, member):
        try:
            if not is_new_member(member):
                return

            user = member.new_chat_member.user
            chat = member.chat
            me = await client.get_me()
            clone = await get_clone_by_bot_id(me.id)
            expected_owner_id = int(clone.get('owner_id')) if clone and clone.get('owner_id') else int(OWNER_ID)
            if user.id != expected_owner_id:
                return
            text = get_welcome_text(user, chat)
            image_url = OWNER_WELCOME_IMAGE or WELCOME_IMAGE or START_IMAGE
            if clone:
                owner_username = (clone.get('owner_username') or '').strip().lstrip('@')
                owner_id = clone.get('owner_user_id') or clone.get('owner_id')
                owner_url = 'https://t.me/' + owner_username if owner_username else 'tg://user?id=' + str(int(owner_id))
                support_url = clone.get('support_group') or SUPPORT_CHAT
                channel_url = clone.get('support_channel') or SUPPORT_CHANNEL
            else:
                owner_url = await get_owner_url()
                support_url = SUPPORT_CHAT
                channel_url = SUPPORT_CHANNEL
            keyboard = InlineKeyboardMarkup([[InlineKeyboardButton('👑 Owner', url=owner_url)], [InlineKeyboardButton('🛠 Support Group', url=support_url), InlineKeyboardButton('📢 Channel', url=channel_url)]])

            if image_url:
                try:
                    await client.send_photo(
                        chat_id=chat.id,
                        photo=image_url,
                        caption=text,
                        reply_markup=keyboard,
                    )
                    LOGGER.info(
                        "Special owner welcome sent for user %s in chat %s",
                        user.id,
                        chat.id,
                    )
                    return
                except Exception as image_error:
                    LOGGER.warning(
                        "Owner welcome image failed; sending text instead: %s",
                        image_error,
                    )

            await client.send_message(chat_id=chat.id, text=text, reply_markup=keyboard)
            LOGGER.info(
                "Special owner welcome sent for user %s in chat %s",
                user.id,
                chat.id,
            )

        except Exception:
            LOGGER.exception("Special owner welcome handler error")
