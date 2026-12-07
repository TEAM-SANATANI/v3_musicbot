import logging

from pyrogram import filters, Client
from pyrogram.types import Message
from pyrogram.errors import AccessTokenInvalid

from config import API_ID, API_HASH, START_IMAGE
from sudo_manager import is_sudo_user

from database.clone_db import (
    save_clone,
    is_token_exist,
    MAX_CLONES,
    count_active_clones,
    get_all_clones,
    get_clone_by_token,
    remove_clone,
)

from clone_manager import clone_manager
from database.clone_db import get_clone_by_bot_id, update_clone_settings
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from player_ui import stylize
from buttons import styled_button
from urllib.parse import urlparse

LOGGER = logging.getLogger(__name__)
clone_waiting = {}
clone_profile_waiting = {}


async def is_clone_admin(user_id: int):
    return await is_sudo_user(user_id)


async def process_clone_token(message: Message, token: str):
    user_id = message.from_user.id

    if not await is_clone_admin(user_id):
        clone_waiting.pop(user_id, None)
        return

    token = token.strip()
    if ":" not in token or len(token) < 40 or any(ch.isspace() for ch in token):
        return await message.reply_text(
            "❌ Invalid token format. Send the complete token exactly as BotFather provided it."
        )

    if await is_token_exist(token):
        clone_waiting.pop(user_id, None)
        return await message.reply_text("⚠️ This bot token is already registered.")

    count = await count_active_clones()
    if count >= MAX_CLONES:
        clone_waiting.pop(user_id, None)
        return await message.reply_text(f"❌ Maximum clone limit reached ({MAX_CLONES}).")

    status = await message.reply_text("⏳ Validating your bot token...")
    temp_client = None
    clone_saved = False

    try:
        temp_client = Client(
            f"clone_check_{user_id}",
            api_id=API_ID,
            api_hash=API_HASH,
            bot_token=token,
            in_memory=True,
        )
        await temp_client.start()
        me = await temp_client.get_me()
        await temp_client.stop()
        temp_client = None

        saved = await save_clone(
            owner_id=user_id,
            bot_token=token,
            bot_username=me.username,
            bot_id=me.id,
        )
        if not saved:
            return await status.edit_text("❌ Could not save clone. Limit or duplicate.")

        clone_saved = True
        clone_data = await get_clone_by_token(token)
        started = await clone_manager.start_clone(clone_data or {})

        if started:
            await status.edit_text(
                "✅ **BOT CLONED SUCCESSFULLY!**\n\n"
                f"🤖 Bot: @{me.username or 'Unknown'}\n"
                f"👤 Owner ID: `{user_id}`\n\n"
                "Your clone is now online."
            )
        else:
            await status.edit_text(
                "✅ Bot token validated and saved.\n\n"
                "⚠️ Clone saved, but it needs its dedicated assistant session. "
                "Set the matching /clonestringN command, then restart the service."
            )

    except AccessTokenInvalid:
        await status.edit_text(
            "❌ Telegram rejected this bot token. Revoke it in @BotFather and use the newly generated token."
        )
    except Exception:
        LOGGER.exception("Clone operation failed.")
        if clone_saved:
            await status.edit_text("⚠️ Clone saved, but startup failed. Check server logs.")
        else:
            await status.edit_text("❌ Cloning failed. Please check server logs.")
    finally:
        if temp_client is not None:
            try:
                if temp_client.is_connected:
                    await temp_client.stop()
            except Exception:
                LOGGER.exception("Temporary clone client cleanup failed.")
        clone_waiting.pop(user_id, None)


def register_clone_handlers(app):

    @app.on_message(filters.command("clone") & filters.private)
    async def clone_command(client, message: Message):
        if not message.from_user:
            return
        user_id = message.from_user.id
        if not await is_clone_admin(user_id):
            return await message.reply_text("❌ You are not authorized.")
        if user_id in clone_waiting:
            return await message.reply_text(
                "⚠️ Clone process already running. Send the token separately or /cancel."
            )

        count = await count_active_clones()
        if count >= MAX_CLONES:
            return await message.reply_text(f"❌ Maximum clone limit reached ({MAX_CLONES}).")

        parts = (message.text or "").split(maxsplit=1)
        if len(parts) > 1 and parts[1].strip():
            clone_waiting[user_id] = True
            return await process_clone_token(message, parts[1].strip())

        clone_waiting[user_id] = True
        await message.reply_text(
            "🤖 **BOT CLONING SYSTEM**\n\n"
            "Please send your Bot Token in the next message.\n\n"
            "Use /cancel to cancel."
        )

    @app.on_message(filters.command("cancel") & filters.private)
    async def cancel_clone(client, message: Message):
        if not message.from_user:
            return
        user_id = message.from_user.id
        if user_id in clone_waiting:
            clone_waiting.pop(user_id, None)
            await message.reply_text("❌ Clone process cancelled.")

    @app.on_message(filters.command("clones") & filters.private)
    async def list_clones(client, message: Message):
        if not message.from_user:
            return
        user_id = message.from_user.id
        if not await is_clone_admin(user_id):
            return await message.reply_text("❌ Owner/Sudo only.")
        clones = await get_all_clones()
        if not clones:
            return await message.reply_text("No active clones found.")
        lines = [f"**Active Clones ({len(clones)}/{MAX_CLONES}):**\n"]
        for index, clone in enumerate(clones, 1):
            lines.append(f"{index}. @{clone.get('bot_username') or 'Unknown'}")
        await message.reply_text("\n".join(lines))

    @app.on_message(filters.command("removeclone") & filters.private)
    async def remove_clone_cmd(client, message: Message):
        if not message.from_user:
            return
        user_id = message.from_user.id
        if not await is_clone_admin(user_id):
            return await message.reply_text("❌ Owner/Sudo only.")
        parts = (message.text or "").split(None, 1)
        if len(parts) < 2:
            return await message.reply_text("Usage:\n/removeclone bot_username")
        query = parts[1].strip().lstrip("@")
        clones = await get_all_clones()
        target = next(
            (clone for clone in clones if (clone.get("bot_username") or "").lower() == query.lower()),
            None,
        )
        if not target:
            return await message.reply_text("Clone not found.")
        token = target["bot_token"]
        await clone_manager.stop_clone(token)
        removed = await remove_clone(token)
        if removed:
            await message.reply_text(f"✅ Clone removed: @{target.get('bot_username')}")
        else:
            await message.reply_text("❌ Could not remove clone.")

    waiting_for_clone_token = filters.create(
        lambda _, __, message: bool(
            message.from_user and message.from_user.id in clone_waiting
        )
    )

    @app.on_message(
        filters.private
        & filters.text
        & waiting_for_clone_token
        & ~filters.command(["clone", "cancel", "clones", "removeclone"]),
        group=1,
    )
    async def receive_token(client, message: Message):
        if not message.from_user:
            return
        user_id = message.from_user.id
        if user_id not in clone_waiting:
            return
        await process_clone_token(message, message.text or "")


def register_clone_profile_handlers(app):
    async def get_owned_clone(message):
        if not message.from_user:
            return None
        me = await app.get_me()
        clone = await get_clone_by_bot_id(me.id)
        if not clone or int(clone.get('owner_id', 0)) != int(message.from_user.id):
            return None
        return clone

    async def resolve_owner(client, value):
        # Username links do not require the bot to resolve the user's account.
        import re
        value = (value or '').strip()
        if value.startswith('@'):
            username = value[1:]
            if re.fullmatch(r'[A-Za-z0-9_]{5,32}', username):
                return None, username
            raise ValueError('Invalid username. Send @username (5–32 letters, numbers or underscores).')
        if value.isdigit() and 5 <= len(value) <= 15:
            return int(value), None
        raise ValueError('Send @username or a numeric Telegram user ID (5–15 digits).')

    def valid_telegram_link(value):
        parsed = urlparse(value)
        return parsed.scheme in ('https', 'http') and parsed.netloc in ('t.me', 'telegram.me', 'www.t.me')

    def profile_keyboard():
        return InlineKeyboardMarkup([
            [styled_button(stylize('👤 Set Owner'), style='success', callback_data='cloneprof:owner')],
            [styled_button(stylize('👥 Set Support Group'), style='primary', callback_data='cloneprof:group')],
            [styled_button(stylize('📢 Set Support Channel'), style='danger', callback_data='cloneprof:channel')],
        ])

    async def show_profile(client, message, clone):
        owner = clone.get('owner_username') or clone.get('owner_user_id') or clone.get('owner_id')
        support = clone.get('support_group') or 'Not set'
        channel = clone.get('support_channel') or 'Not set'
        caption = (
            f"🎵 <b>{stylize('V3 MUSIC CLONE PROFILE')}</b>\n\n"
            f"👤 <b>{stylize('Owner')}:</b> {owner}\n"
            f"👥 <b>{stylize('Support Group')}:</b> {support}\n"
            f"📢 <b>{stylize('Support Channel')}:</b> {channel}\n\n"
            f"{stylize('Choose a button below to update your clone profile.')}"
        )
        try:
            await client.send_photo(
                message.chat.id,
                photo=START_IMAGE,
                caption=caption,
                reply_markup=profile_keyboard()
            )
        except Exception:
            LOGGER.exception("Could not send clone profile image; sending text panel.")
            await message.reply_text(caption, reply_markup=profile_keyboard(), disable_web_page_preview=True)

    @app.on_message(filters.command(['setbotowner', 'cloneowner']) & filters.private)
    async def set_clone_owner(client, message):
        clone = await get_owned_clone(message)
        if not clone:
            return await message.reply_text(stylize('Only this clone owner can change its public owner profile.'))
        parts = (message.text or '').split(maxsplit=1)
        if len(parts) < 2:
            return await message.reply_text(stylize('Usage: /setbotowner @username OR /setbotowner USER_ID'))
        try:
            owner_id, username = await resolve_owner(client, parts[1])
            await update_clone_settings(
                (await client.get_me()).id,
                {'owner_user_id': owner_id, 'owner_username': username},
            )
            await message.reply_text(\n                stylize('OWNER SUCCESSFULLY SET') + '\\n\\n' +\n                'Owner: ' + (('@' + username) if username else str(owner_id))\n            )
        except Exception:
            await message.reply_text(stylize('Unable to resolve that owner. Use a valid @username or numeric user ID.'))

    async def set_clone_link(client, message, field, command):
        clone = await get_owned_clone(message)
        if not clone:
            return await message.reply_text(stylize('Only this clone owner can change its support links.'))
        parts = (message.text or '').split(maxsplit=1)
        if len(parts) < 2 or not valid_telegram_link(parts[1].strip()):
            return await message.reply_text(stylize('Usage: /' + command + ' https://t.me/your_group_or_channel'))
        await update_clone_settings((await client.get_me()).id, {field: parts[1].strip()})
        label = 'SUPPORT GROUP SUCCESSFULLY SET' if field == 'support_group' else 'SUPPORT CHANNEL SUCCESSFULLY SET'\n        await message.reply_text(stylize(label) + '\\n\\n' + parts[1].strip(), disable_web_page_preview=True)

    @app.on_message(filters.command(['setsupportgroup', 'clonesupport']) & filters.private)
    async def set_clone_support(client, message):
        await set_clone_link(client, message, 'support_group', 'setsupportgroup')

    @app.on_message(filters.command(['setsupportchannel', 'clonechannel']) & filters.private)
    async def set_clone_channel(client, message):
        await set_clone_link(client, message, 'support_channel', 'setsupportchannel')

    @app.on_message(filters.command('cloneprofile') & filters.private)
    async def clone_profile(client, message):
        clone = await get_owned_clone(message)
        if not clone:
            return await message.reply_text(stylize('This command is available to the owner of a registered clone.'))
        await show_profile(client, message, clone)

    @app.on_callback_query(filters.regex(r'^cloneprof:(owner|group|channel)$'))
    async def clone_profile_callback(client, query):
        if not query.from_user:
            return await query.answer('Unable to identify you.', show_alert=True)
        me = await client.get_me()
        bot_id = int(me.id)
        clone = await get_clone_by_bot_id(bot_id)
        if not clone or int(clone.get('owner_id', 0)) != int(query.from_user.id):
            return await query.answer('Only this clone owner can change these settings.', show_alert=True)

        field = query.data.split(':', 1)[1]
        prompts = {
            'owner': ('owner', 'SET PUBLIC OWNER', 'Send only one value: a username or a numeric Telegram user ID.'),
            'group': ('support_group', 'SET SUPPORT GROUP', 'Send only the group link. Public example: https://t.me/yourgroup\nPrivate example: https://t.me/+InviteCode'),
            'channel': ('support_channel', 'SET SUPPORT CHANNEL', 'Send only the channel link. Public example: https://t.me/yourchannel\nPrivate example: https://t.me/+InviteCode'),
        }
        clone_profile_waiting[(bot_id, int(query.from_user.id))] = {'field': prompts[field][0], 'bot_id': bot_id}
        await query.answer('Send the requested value in your next message.')
        prompt_field, prompt_title, prompt_body = prompts[field]
        if field == 'owner':
            prompt_body += '\nUsername example: @Noturstype\nNumeric ID example: 123456789'
        await query.message.reply_text(
            stylize(prompt_title) + '\n\n' + prompt_body + '\n\nSend /cancel to stop.',
            disable_web_page_preview=True,
        )

    @app.on_message(
        filters.private & filters.text,
        group=5,
    )
    async def receive_clone_profile_value(client, message):
        if not message.from_user:
            return
        me = await client.get_me()
        bot_id = int(me.id)
        user_id = int(message.from_user.id)
        pending_key = (bot_id, user_id)
        pending = clone_profile_waiting.get(pending_key)
        if not pending:
            return

        value = (message.text or '').strip()
        if value.lower() == '/cancel':
            clone_profile_waiting.pop(pending_key, None)
            return await message.reply_text(stylize('Profile update cancelled.'))

        clone = await get_clone_by_bot_id(bot_id)
        if not clone or int(clone.get('owner_id', 0)) != user_id:
            clone_profile_waiting.pop(pending_key, None)
            return await message.reply_text(stylize('You are not authorized to update this clone profile.'))

        field = pending['field']
        try:
            if field == 'owner':
                owner_id, username = await resolve_owner(client, value)
                values = {'owner_user_id': owner_id, 'owner_username': username}
            else:
                if not valid_telegram_link(value):
                    raise ValueError('Invalid link. Send a Telegram link beginning with https://t.me/')
                values = {field: value}

            saved = await update_clone_settings(bot_id, values)
            if not saved:
                raise RuntimeError('The clone profile could not be saved to the database. Please try again.')

            clone_profile_waiting.pop(pending_key, None)
            if field == 'owner':
                success_title = 'OWNER SUCCESSFULLY SET'
                saved_value = ('@' + username) if username else str(owner_id)
                value_label = 'Owner: '
            elif field == 'support_group':
                success_title = 'SUPPORT GROUP SUCCESSFULLY SET'
                saved_value = value
                value_label = 'Group: '
            else:
                success_title = 'SUPPORT CHANNEL SUCCESSFULLY SET'
                saved_value = value
                value_label = 'Channel: '

            await message.reply_text(
                stylize(success_title) + '\n\n' + value_label + saved_value +
                '\n\n' + stylize('Use /cloneprofile to view your updated settings.'),
                disable_web_page_preview=True,
            )
        except Exception as exc:
            LOGGER.exception('Clone profile update failed for bot %s, field %s.', bot_id, field)
            await message.reply_text(
                stylize(str(exc) or 'Invalid value. Please try again.'),
                disable_web_page_preview=True,
            )



def register_clone_redirect_handler(app):
    @app.on_message(filters.command('clone') & filters.private)
    async def clone_redirect(client, message):
        # Resolve the identity dynamically so every deployed bot links to itself.
        try:
            me = await client.get_me()
            username = (me.username or '').strip().lstrip('@')
        except Exception:
            LOGGER.exception("Could not resolve the current bot username for /clone.")
            username = ''

        if not username:
            return await message.reply_text(
                stylize('This deployed bot does not have a public username. Please check its BotFather settings.')
            )

        keyboard = InlineKeyboardMarkup([[
            InlineKeyboardButton(
                '🤖 Open @' + username,
                url='https://t.me/' + username
            )
        ]])
        await message.reply_text(
            stylize('Open this currently deployed bot using the button below: @' + username),
            reply_markup=keyboard,
            disable_web_page_preview=True
        )
