
from html import escape

from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButtonStyle

from player_ui import stylize, format_duration, progress_button_text
from config import MAIN_OWNER_ID


_BUTTON_STYLES = {
    "primary": KeyboardButtonStyle(bg_primary=True),
    "success": KeyboardButtonStyle(bg_success=True),
    "danger": KeyboardButtonStyle(bg_danger=True),
}


def styled_button(text, *args, style="primary", **kwargs):
    """Create a Telegram inline button with a supported background style."""
    return InlineKeyboardButton(
        text,
        *args,
        style=_BUTTON_STYLES.get(style, _BUTTON_STYLES["primary"]),
        **kwargs,
    )

def start_buttons(owner_id: int, support: str, channel: str, bot_username: str):
    rows = []

    if bot_username:
        rows.append([
            styled_button(
                stylize("➕ Add Me to Group"),
                style="success",
                url=f"https://t.me/{bot_username}?startgroup=true",
            )
        ])

    extra = []

    if support and support.startswith("http"):
        extra.append(
            styled_button(
                stylize("💬 Support"),
                url=support,
            )
        )

    if channel and channel.startswith("http"):
        extra.append(
            styled_button(
                stylize("📢 Channel"),
                url=channel,
            )
        )

    if extra:
        rows.append(extra)

    rows.append([
        styled_button(
            stylize("🆘 Help"),
            callback_data="help_cmd",
        )
    ])

    return InlineKeyboardMarkup(rows)


def help_buttons(page=0):
    """Return the central, paginated command-help keyboard."""
    return command_help_keyboard(page)


def stream_buttons(
    chat_id: int,
    elapsed=0,
    duration=0,
    loop_mode="off",
    shuffle=False,
    owner_url=None,
    more_open=False,
    is_live=False,
    autoplay_enabled=True,
    bot_username=None,
    thumbnail_enabled=True,
):
    loop_label = "ON" if str(loop_mode).lower() not in ("off", "none", "false", "0") else "OFF"
    shuffle_label = "ON" if shuffle else "OFF"
    progress_text = progress_button_text(elapsed, duration)

    rows = [
        [styled_button(progress_text, callback_data=f"ctrl_progress|{chat_id}")],
        [
            styled_button("▷", callback_data=f"ctrl_resume|{chat_id}"),
            styled_button("Ⅱ", callback_data=f"ctrl_pause|{chat_id}"),
            styled_button("↻", callback_data=f"ctrl_loop|{chat_id}"),
            styled_button("‣‣I", callback_data=f"ctrl_skip|{chat_id}"),
            styled_button("▢", style="danger", callback_data=f"ctrl_stop|{chat_id}"),
        ],
    ]

    if more_open:
        rows.extend([
            [
                styled_button(
                    stylize(f"📼 AUTOPLAY : {'ON' if autoplay_enabled else 'OFF'}"),
                    style="success" if autoplay_enabled else "danger",
                    callback_data=f"ctrl_autoplay|{chat_id}",
                ),
            ],
            [
                styled_button(
                    stylize(f"🖼 THUMBNAIL : {'ON' if thumbnail_enabled else 'OFF'}"),
                    style="success" if thumbnail_enabled else "danger",
                    callback_data=f"ctrl_thumbnail|{chat_id}",
                ),
            ],
        ])

        if bot_username:
            rows.append([
                styled_button(
                    stylize("➕ ADD ME"),
                    style="success",
                    url=f"https://t.me/{bot_username}?startgroup=true",
                )
            ])

        if is_live:
            rows.append([
                styled_button(
                    stylize("🔴 LIVE NOW"),
                    callback_data=f"live_now|{chat_id}",
                )
            ])

        rows.extend([
            [
                styled_button(
                    stylize(f"🔁 LOOP: {loop_label}"),
                    callback_data=f"ctrl_loop|{chat_id}",
                ),
                styled_button(
                    stylize(f"🔀 SHUFFLE: {shuffle_label}"),
                    callback_data=f"ctrl_shuffle|{chat_id}",
                ),
            ],
            [
                styled_button(
                    stylize("🎶 QUEUE"),
                    callback_data=f"ctrl_queue|{chat_id}",
                ),
                styled_button(
                    stylize("👑 OWNER"),
                    url=owner_url or f"tg://user?id={MAIN_OWNER_ID}",
                ),
            ],
            [
                styled_button(
                    stylize("➖ LESS"),
                    callback_data=f"ctrl_more|{chat_id}|0",
                ),
            ],
        ])
    else:
        rows.append([
            styled_button(
                stylize("➕ MORE"),
                callback_data=f"ctrl_more|{chat_id}|1",
            ),
        ])

    return InlineKeyboardMarkup(rows)



def queue_notice_buttons(chat_id: int):
    """Compact playback controls shown on each queued-track notification."""
    return InlineKeyboardMarkup([
        [
            styled_button("Ⅱ", callback_data=f"ctrl_pause|{chat_id}"),
            styled_button("▷", callback_data=f"ctrl_resume|{chat_id}"),
            styled_button("▢", style="danger", callback_data=f"ctrl_stop|{chat_id}"),
            styled_button("‣‣I", callback_data=f"ctrl_skip|{chat_id}"),
        ]
    ])


def queue_buttons(
    chat_id: int,
    loop_mode="off",
    shuffle=False,
):
    loop_label = "ON" if str(loop_mode).lower() not in ("off", "none", "false", "0") else "OFF"
    shuffle_label = "ON" if shuffle else "OFF"

    return InlineKeyboardMarkup([
        [
            styled_button(
                stylize("▷ RESUME"),
                callback_data=f"ctrl_resume|{chat_id}",
            ),
            styled_button(
                stylize("Ⅱ PAUSE"),
                callback_data=f"ctrl_pause|{chat_id}",
            ),
        ],
        [
            styled_button(
                stylize("⏭ SKIP"),
                callback_data=f"ctrl_skip|{chat_id}",
            ),
            styled_button(
                stylize("⏹ STOP"),
                style="danger",
                callback_data=f"ctrl_stop|{chat_id}",
            ),
        ],
        [
            styled_button(
                stylize(f"🔁 LOOP: {loop_label}"),
                callback_data=f"ctrl_loop|{chat_id}",
            ),
            styled_button(
                stylize(f"🔀 SHUFFLE: {shuffle_label}"),
                callback_data=f"ctrl_shuffle|{chat_id}",
            ),
        ],
        [
            styled_button(
                stylize("✖ CLOSE"),
                callback_data="ctrl_close",
            )
        ],
    ])



HELP_COMMANDS = {
    "genstring": ("🔐 String Session Generator", "Owner Tools", "/genstring", "Generate Pyrogram or Telegram (Telethon) user/bot string sessions in a private guided login flow. OTP and 2FA messages are deleted after processing; generated sessions are secret.", "Available to all users in private chat. Use only accounts/bots you own; the session is sent only to your own chat and must never be shared.", "/genstring"),
    "start": ("🚀 Start", "General", "/start", "Open the bot welcome panel and main navigation.", "Private chat or group.", "/start"),
    "help": ("🆘 Help", "General", "/help", "Open the interactive command directory. Every command has its own help button.", "Anyone.", "/help"),
    "autoplay": ("▶️ Autoplay", "Music", "Automatic after the current track ends", "Automatically starts the next queued track when the current song or stream finishes. Queue playback and player progress update together.", "Works while the bot and assistant remain connected to the voice chat.", "Add tracks to the queue with /play"),
    "livemode": ("🔴 Live Mode", "Music", "LIVE NOW button on a detected YouTube live stream", "Detects an active YouTube live stream, switches it to video mode and provides a LIVE NOW button to reconnect the live source directly in the group voice chat.", "Group; assistant must be in the voice chat and video streaming must be supported.", "Search/play a currently live YouTube stream"),
    "play": ("🎵 Play", "Music", "/play <song name or link>", "Search and stream audio in the group's voice chat.", "Group; bot and assistant must have voice-chat access.", "/play Arijit Singh"),
    "vplay": ("🎬 Video Play", "Music", "/vplay <song name or link>", "Search and stream video in the voice chat.", "Group; video streaming support and permissions required.", "/vplay Kesariya"),
    "joinuserbot": ("👤 Join Assistant", "Music", "/joinuserbot", "Ask the assistant account to join the current group/call when supported.", "Group admin may need to add the assistant.", "/joinuserbot"),
    "pause": ("⏸ Pause", "Music", "/pause", "Pause the current voice-chat stream.", "Group admin or authorized user.", "/pause"),
    "resume": ("▶️ Resume", "Music", "/resume", "Resume a paused voice-chat stream.", "Group admin or authorized user.", "/resume"),
    "skip": ("⏭ Skip", "Music", "skip (or adisha skip / baby skip)", "Skip the currently playing track and continue the queue. This handler uses a text trigger, not /skip.", "Group admin.", "skip"),
    "stop": ("⏹ Stop", "Music", "/stop", "Stop playback and clear the active queue.", "Group admin or authorized user.", "/stop"),
    "queue": ("📜 Queue", "Music", "/queue", "Show tracks waiting in the current group queue.", "Group.", "/queue"),
    "now": ("🎧 Now Playing", "Music", "/now", "Show the currently playing track and its details.", "Group.", "/now"),
    "loop": ("🔁 Loop", "Music", "/loop [off|track|queue]", "Cycle repeat mode or set it to off, track or queue.", "Group admin.", "/loop queue"),
    "shuffle": ("🔀 Shuffle", "Music", "/shuffle", "Shuffle the pending tracks in the queue.", "Group admin or authorized user.", "/shuffle"),
    "remove": ("➖ Remove Track", "Music", "/remove <queue number>", "Remove a selected track from the queue.", "Group admin or authorized user.", "/remove 2"),
    "clearqueue": ("🧹 Clear Queue", "Music", "/clearqueue", "Remove all pending tracks from the queue.", "Group admin or authorized user.", "/clearqueue"),
    "settings": ("⚙️ Settings", "Music", "/settings", "Open group playback and music settings.", "Group admin.", "/settings"),
    "thum": ("🖼 Thumbnail Toggle", "Music", "/thum on | /thum off", "Turn the current group's music player thumbnail on or off. The player panel updates immediately.", "Group admin or authorized music user.", "/thum off"),
    "thumbnail": ("🖼 Thumbnail", "Music", "/thumbnail on | /thumbnail off", "Alias of /thum; enable or disable the player thumbnail.", "Group admin or authorized music user.", "/thumbnail on"),
    "authadd": ("➕ Add Auth User", "Music", "/authadd <user id>", "Allow a trusted user to use restricted music controls.", "Group admin.", "/authadd 123456789"),
    "authremove": ("➖ Remove Auth", "Music", "/authremove <user id>", "Remove a user from the authorized music-user list.", "Group admin.", "/authremove 123456789"),
    "authlist": ("👥 Auth List", "Music", "/authlist", "Show users currently authorized in this group.", "Group admin.", "/authlist"),
    "clone": ("🧬 Clone Bot", "Clone", "/clone <bot token>", "Connect a Telegram bot token as a personal clone.", "Private chat; use only a bot token you own.", "/clone YOUR_BOT_TOKEN"),
    "clones": ("📋 My Clones", "Clone", "/clones", "List clone bots connected to your account.", "Private chat.", "/clones"),
    "removeclone": ("🗑 Remove Clone", "Clone", "/removeclone <bot username>", "Disconnect one of your connected clone bots.", "Private chat.", "/removeclone @your_bot"),
    "cloneprofile": ("🎨 Clone Profile Setup", "Clone", "/cloneprofile", "Open the profile panel. Tap Set Owner and send @username (example: @Noturstype) OR a numeric Telegram user ID (example: 123456789). Tap Set Support Group and send https://t.me/yourgroup. Tap Set Support Channel and send https://t.me/yourchannel. For private groups/channels, send the invite link https://t.me/+InviteCode. Send only the value, not an explanation. Use /cancel to stop.", "Only the creator/owner of that registered clone can edit its profile. Open the clone bot in a private chat.", "/cloneprofile"),
    "setbotowner": ("👤 Set Clone Owner", "Clone", "/setbotowner @username OR USER_ID", "Set the public owner shown in your clone profile and owner button. A username is saved as a public t.me link; a numeric ID is saved as a Telegram user ID. You can also use Set Owner inside /cloneprofile.", "Only the creator/owner of that registered clone. Send one value only.", "/setbotowner @Noturstype"),
    "setsupportgroup": ("👥 Set Support Group", "Clone", "/setsupportgroup https://t.me/yourgroup", "Set the support group link for your clone. You can also use Set Support Group inside /cloneprofile. For a private group, send its invite link (https://t.me/+InviteCode).", "Only the creator/owner of that registered clone. Send the link only.", "/setsupportgroup https://t.me/yourgroup"),
    "setsupportchannel": ("📢 Set Support Channel", "Clone", "/setsupportchannel https://t.me/yourchannel", "Set the support channel link for your clone. You can also use Set Support Channel inside /cloneprofile. For a private channel, send its invite link (https://t.me/+InviteCode).", "Only the creator/owner of that registered clone. Send the link only.", "/setsupportchannel https://t.me/yourchannel"),
    "cancel": ("✖ Cancel", "General", "/cancel", "Cancel a supported ongoing clone/tagging operation.", "Where the operation is active.", "/cancel"),
    "autotag": ("⏰ Scheduled Reminders", "Group Tools", "/autotag on|off|status", "Enable or disable four daily group reminders at 6 AM, 1 PM, 6 PM and 10 PM IST. These are plain messages and never mention members. Default: OFF.", "Group admin; each group opts in separately.", "/autotag on"),
    "tagall": ("📣 Tag All", "Group Tools", "/tagall [message]", "Shows 1–5 member-limit buttons. After selecting a limit, sends your message with that many mentions, the V3 Music start image and styled font. Aliases: /utag, /uall, /all and /tagmember.", "Group admin; bot must be admin to read the member list. Short cooldown per group.", "/tagall Good morning everyone"),
    "all": ("📣 All", "Group Tools", "/all [message]", "Alias of /tagall. Select 1–5 mentions before sending. Other aliases: /utag, /uall and /tagmember.", "Group admin.", "/all Good morning"),
    "tagmember": ("👥 Tag Members", "Group Tools", "/tagmember [message]", "Alias of /tagall. Select a mention limit from 1 to 5. Other aliases: /utag, /uall and /all.", "Group admin.", "/tagmember Hello everyone"),
    "tr": ("🌐 Translate", "Utilities", "/tr <text>", "Translate the supplied text using the configured translation service.", "Private chat or group.", "/tr Hello, how are you?"),
    "adisa": ("💬 Adisa", "Chatbot", "adisa <message>", "Use the Adisa conversational trigger. Aliases: disa and disha.", "Send as a normal message; prefix may be optional.", "adisa kaise ho"),
    "disa": ("💬 Disa", "Chatbot", "disa <message>", "Alias of the Adisa conversational trigger.", "Normal message.", "disa hello"),
    "disha": ("💬 Disha", "Chatbot", "disha <message>", "Alias of the Adisa conversational trigger.", "Normal message.", "disha hello"),
    "chatbot": ("🤖 Chatbot Toggle", "Chatbot", "/chatbot on|off", "Enable or disable the Vick-style group chatbot.", "Group admin; MongoDB chatbot collections must be configured.", "/chatbot on"),
    "antigali": ("🛡 Anti-Abuse", "Protection", "/antigali", "Open abusive-word protection settings for this group.", "Group admin.", "/antigali"),
    "galiadd": ("➕ Add Blocked Word", "Protection", "/galiadd <word>", "Add a word or phrase to the group's blocked-word list.", "Group admin.", "/galiadd example"),
    "galidel": ("➖ Delete Blocked Word", "Protection", "/galidel <word>", "Remove a word or phrase from the blocked-word list.", "Group admin.", "/galidel example"),
    "galiwords": ("📃 Blocked Words", "Protection", "/galiwords", "List blocked words configured for the group.", "Group admin.", "/galiwords"),
    "resetwarn": ("♻️ Reset Abuse Warns", "Protection", "/resetwarn <user reply or id>", "Reset anti-abuse warning count for a member.", "Group admin.", "/resetwarn 123456789"),
    "rules": ("📜 Group Rules", "Protection", "/rules", "Show the group's student-protection rules and warning policy.", "Group.", "/rules"),
    "warns": ("⚠️ My Warnings", "Protection", "/warns", "Show your current moderation warning count.", "Group.", "/warns"),
    "resetwarns": ("♻️ Reset Warnings", "Protection", "/resetwarns <user reply or id>", "Reset moderation warnings for a member.", "Group admin.", "/resetwarns 123456789"),
    "checkbio": ("🔎 Check Bio", "Protection", "/checkbio [reply to user]", "Check the target member's bio for group/channel promotion links when Telegram exposes that bio.", "Group; assistant session and required permissions.", "/checkbio"),
    "vdownload": ("⬇️ Video Download", "Downloader", "/vdownload <video URL>", "Download a public video link supported by yt-dlp. Supported links may also auto-download when posted.", "Private chat or group; public, non-DRM content only.", "/vdownload https://example.com/video"),
    "edit": ("🎞 Edit Media", "Editor", "/edit (reply to photo/video)", "Open the media editor for a replied-to photo or video. Aliases: /photoedit and /videoedit.", "Reply to supported media.", "/edit"),
    "photoedit": ("🖼 Photo Edit", "Editor", "/photoedit (reply to photo)", "Open the editor for a replied-to photo.", "Reply to a photo.", "/photoedit"),
    "videoedit": ("🎬 Video Edit", "Editor", "/videoedit (reply to video)", "Open the editor for a replied-to video.", "Reply to a video.", "/videoedit"),
    "photo2video": ("🪄 Photo to Video", "Editor", "/photo2video", "Start creating a video from uploaded photos.", "Follow the prompts in chat.", "/photo2video"),
    "timeline": ("🎬 Timeline", "Editor", "/timeline", "Start a multi-photo/video timeline editing session.", "Upload media and follow the prompts.", "/timeline"),
    "timeline_music": ("🎵 Timeline Music", "Editor", "/timeline_music <audio or URL>", "Add background music to the active timeline project.", "An active timeline project.", "/timeline_music"),
    "timeline_order": ("🔢 Timeline Order", "Editor", "/timeline_order 3,1,2", "Set the order of uploaded timeline clips.", "An active timeline project.", "/timeline_order 2,1,3"),
    "timeline_duration": ("⏱ Clip Duration", "Editor", "/timeline_duration 1=5", "Set clip duration or trim ranges in the timeline.", "An active timeline project.", "/timeline_duration 1=5 2=3-12"),
    "timeline_done": ("✅ Finish Timeline", "Editor", "/timeline_done", "Render the active timeline project.", "An active timeline project.", "/timeline_done"),
    "timeline_cancel": ("✖ Cancel Timeline", "Editor", "/timeline_cancel", "Cancel and clear the active timeline project.", "An active timeline project.", "/timeline_cancel"),
    "edithelp": ("❔ Editor Help", "Editor", "/edithelp", "Show supported editor operations, quality options and workflow.", "Anyone.", "/edithelp"),
    "logo": ("✨ Logo Maker", "Creative", "/logo [style] <text>", "Generate a logo. Use /logo list to view styles; supported styles include neon, gold and gaming.", "Private chat or group.", "/logo neon Govind"),
    "owner": ("👑 Public Owner", "Owner", "/owner", "Show the profile linked by the owner button on the playing panel.", "Anyone.", "/owner"),
    "setowner": ("⚙️ Set Public Owner", "Owner", "/setowner @username|user_id|default", "Change the public owner button target or restore the secure main owner.", "Immutable MAIN_OWNER_ID only; SUDO users cannot change it.", "/setowner @username"),
    "eval": ("🧪 Safe Eval", "Owner", "/eval <python expression>", "Run the restricted safe test evaluator. Alias: /test.", "Bot owner only; this is not unrestricted Python execution.", "/eval print('Hello')"),
    "test": ("🧪 Test", "Owner", "/test <expression>", "Alias of the restricted safe evaluator.", "Bot owner only.", "/test 2 + 2"),
    "whisper": ("🔒 Whisper", "Inline", "@botusername username message", "Send a private whisper using Telegram inline mode. Supports one-time whisper.", "Enable inline mode with @BotFather; use the bot in any chat.", "@botusername @username Secret message"),
    "welcome": ("👋 Welcome", "Group Tools", "Automatic on member join", "Send a welcome image and owner/support buttons when a new member joins.", "Automatic; bot needs permission to send photos/messages.", "Add a member to the group"),
    "stoputag": ("🛑 Stop TagAll", "Group Tools", "/stoputag", "Cancel your pending TagAll limit selection. Aliases: /stopuall, /offutag, /offuall, /utagoff, /ualloff and /stopall.", "Group admin.", "/stoputag"),
    "stopuall": ("🛑 Stop UAll", "Group Tools", "/stopuall", "Alias of /stoputag; cancel your pending TagAll selection.", "Group admin.", "/stopuall"),
    "utag": ("📣 UTag", "Group Tools", "/utag [message]", "Choose a limit from 1 to 5, then send your styled message with that many member mentions. Aliases: /uall, /tagall, /all and /tagmember.", "Group admin; bot must be admin to read the member list. A short group cooldown applies.", "/utag Good morning everyone"),
    "uall": ("📣 UAll", "Group Tools", "/uall [message]", "Alias of /tagall. Select a limit from 1 to 5 before sending the styled message and member mentions.", "Group admin; bot must be admin to read the member list.", "/uall Good morning"),
    "vcadd": ("➕ Add VC Raid Audio", "VC Raid", "/vcadd (reply to video)", "Extract audio from a replied-to video and add it to the custom VC raid playlist.", "Owner/SUDO only; assistant and FFmpeg must be configured.", "Reply to a video with /vcadd"),
    "vcraid": ("🔊 VC Raid", "VC Raid", "/vcraid", "Start a voice-chat stream using a random track from the VC raid playlist.", "Owner/SUDO only; bot/assistant must have required group and voice-chat access.", "/vcraid"),
    "vraid": ("🎧 Video Reply Raid", "VC Raid", "/vraid (reply to audio/video)", "Stream the replied-to audio or video in the target group's voice chat.", "Owner/SUDO only; supported media and voice-chat permissions required.", "Reply to media with /vraid"),
    "raidpause": ("⏸ Raid Pause", "VC Raid", "/raidpause [group]", "Pause the active VC raid stream.", "Owner/SUDO only.", "/raidpause"),
    "raidresume": ("▶️ Raid Resume", "VC Raid", "/raidresume [group]", "Resume a paused VC raid stream.", "Owner/SUDO only.", "/raidresume"),
    "raidend": ("⏹ Raid End", "VC Raid", "/raidend [group]", "End the active VC raid stream.", "Owner/SUDO only.", "/raidend"),
    "toaudio": ("🎵 Extract Audio", "Media Tools", "/toaudio (reply to video)", "Convert a replied-to video into an MP3 audio file. Alias: /extractaudio.", "Private chat or group; reply to supported video media.", "Reply to a video with /toaudio"),
    "extractaudio": ("🎵 Extract Audio", "Media Tools", "/extractaudio (reply to video)", "Alias of /toaudio; extract an MP3 audio file from replied-to video.", "Private chat or group.", "Reply to a video with /extractaudio"),
    "bin": ("💳 BIN Lookup", "Utilities", "/bin <6–8 digits>", "Look up informational bank, country, network and card-type data from a BIN/IIN prefix. Aliases: /ccbin and /bininfo.", "Do not send a full card number, CVV or expiry date.", "/bin 457173"),
    "ccbin": ("💳 BIN Lookup", "Utilities", "/ccbin <6–8 digits>", "Alias of /bin for informational BIN/IIN lookup.", "Do not send full card details.", "/ccbin 457173"),
    "bininfo": ("💳 BIN Information", "Utilities", "/bininfo <6–8 digits>", "Alias of /bin for informational BIN/IIN lookup.", "Do not send full card details.", "/bininfo 457173"),
    "phone": ("📱 Phone Lookup", "Utilities", "/phone <number>", "Run the configured phone-number information lookup.", "Use only for lawful, consent-based purposes.", "/phone +911234567890"),
    "couples": ("💞 Couples", "Fun", "/couples", "Show the couples feature for the current group.", "Group.", "/couples"),
    "loveraid": ("💗 Love Raid", "Fun", "/loveraid", "Start the love-raid feature.", "Group or private chat.", "/loveraid"),
    "dlove": ("💌 DLove", "Fun", "/dlove", "Run the DLove variation of the love-raid feature.", "Group or private chat.", "/dlove"),
    "insta": ("📸 Instagram", "Downloader", "/insta <Instagram URL>", "Download supported public Instagram media.", "Public content only; availability depends on Instagram access.", "/insta https://www.instagram.com/p/xxxx/"),
    "ping": ("🏓 Ping", "Tools", "/ping", "Check the bot's response latency. Alias: /alive.", "Anyone.", "/ping"),
    "alive": ("💚 Alive", "Tools", "/alive", "Show that the bot is online. Alias: /ping.", "Anyone.", "/alive"),
    "reload": ("🔄 Reload Admin Cache", "Tools", "/reload", "Refresh the group's cached administrator information. Aliases: /refresh and /admincache.", "Group; required admin permissions.", "/reload"),
    "refresh": ("🔄 Refresh Admin Cache", "Tools", "/refresh", "Alias of /reload; refresh the group's administrator cache.", "Group.", "/refresh"),
    "admincache": ("🔄 Admin Cache", "Tools", "/admincache", "Alias of /reload; refresh the group's administrator cache.", "Group.", "/admincache"),
    "speedtest": ("🚀 Speed Test", "Tools", "/speedtest", "Run a server network speed test. Alias: /spt.", "SUDO only.", "/speedtest"),
    "spt": ("🚀 Speed Test", "Tools", "/spt", "Alias of /speedtest.", "SUDO only.", "/spt"),
    "active": ("🎙 Active Voice Chats", "Tools", "/active", "List active voice chats managed by the bot. Aliases: /activevc and /activevoice.", "Owner only.", "/active"),
    "activevc": ("🎙 Active Voice Chats", "Tools", "/activevc", "Alias of /active; list active voice chats.", "Owner only.", "/activevc"),
    "activevoice": ("🎙 Active Voice Chats", "Tools", "/activevoice", "Alias of /active; list active voice chats.", "Owner only.", "/activevoice"),
    "status": ("📊 Bot Status", "Tools", "/status", "Show registered users/groups, active voice chats, uptime and server resource usage. Alias: /stats.", "Anyone; SUDO users see additional SUDO count.", "/status"),
    "stats": ("📊 Bot Statistics", "Tools", "/stats", "Alias of /status; show bot and server statistics.", "Anyone.", "/stats"),
    "bebo": ("🖼 Bebo Profile", "Fun", "/bebo", "Show the Bebo profile image feature.", "Anyone.", "/bebo"),
    "v3": ("🎶 V3 Profile", "General", "/v3", "Show the V3 Music profile image feature. Alias: /v3music.", "Anyone.", "/v3"),
    "v3music": ("🎶 V3 Music Profile", "General", "/v3music", "Alias of /v3.", "Anyone.", "/v3music"),
}



HELP_CATEGORIES = {
    "admins": ("👮 ADMINS", ["pause", "resume", "skip", "stop", "settings", "clearqueue"]),
    "auth": ("🔐 AUTH", ["authadd", "authremove", "authlist"]),
    "blacklist": ("🚫 BLACKLIST", ["antigali", "galiadd", "galidel", "galiwords", "warns", "resetwarn", "resetwarns", "rules"]),
    "language": ("🌐 LANGUAGE", ["tr"]),
    "ping": ("🏓 PING", ["ping", "alive"]),
    "play": ("🎵 PLAY", ["play", "vplay", "joinuserbot", "livemode", "thum", "thumbnail"]),
    "queue": ("📜 QUEUE", ["queue", "now", "loop", "shuffle", "remove", "clearqueue", "autoplay"]),
    "stats": ("📊 STATS", ["status", "stats", "speedtest", "spt", "active", "activevc"]),
    "sudoers": ("👑 SUDOERS", ["genstring", "clone", "clones", "removeclone", "cloneprofile", "setbotowner", "setsupportgroup", "setsupportchannel", "vcadd", "vcraid", "vraid", "raidpause", "raidresume", "raidend", "eval", "test"]),
}

# Keep every command help entry reachable, including modules outside the main
# category shortcuts above.
_assigned_help_commands = {
    command
    for _, commands in HELP_CATEGORIES.values()
    for command in commands
}
HELP_CATEGORIES["modules"] = (
    "📦 MORE MODULES",
    [command for command in HELP_COMMANDS if command not in _assigned_help_commands],
)


def help_home_keyboard():
    entries = list(HELP_CATEGORIES.items())
    rows = []
    for index in range(0, len(entries), 3):
        rows.append([
            styled_button(
                stylize(HELP_CATEGORIES[key][0]),
                callback_data=f"help_cat_{key}",
            )
            for key, _ in entries[index:index + 3]
        ])
    rows.append([styled_button("📚 ALL COMMANDS", callback_data="help_page_0")])
    rows.append([styled_button("🔙 BACK", callback_data="start_home")])
    return InlineKeyboardMarkup(rows)


def help_category_keyboard(category, page=0):
    from math import ceil

    item = HELP_CATEGORIES.get(category)
    if not item:
        return help_home_keyboard()

    keys = [key for key in item[1] if key in HELP_COMMANDS]
    page_size = 5
    pages = max(1, ceil(len(keys) / page_size))
    page = max(0, min(int(page), pages - 1))
    selected = keys[page * page_size:(page + 1) * page_size]

    rows = []
    for key in selected:
        rows.append([
            styled_button(
                stylize(HELP_COMMANDS[key][0]),
                style="primary",
                callback_data=f"help_item_{key}",
            )
        ])

    if pages > 1:
        navigation = []
        if page > 0:
            navigation.append(styled_button(
                "⬅️ Previous",
                style="primary",
                callback_data=f"help_cat_page|{category}|{page - 1}",
            ))
        navigation.append(styled_button(
            f"📖 {page + 1}/{pages}",
            style="primary",
            callback_data="help_page_info",
        ))
        if page < pages - 1:
            navigation.append(styled_button(
                "Next ➡️",
                style="primary",
                callback_data=f"help_cat_page|{category}|{page + 1}",
            ))
        rows.append(navigation)

    rows.append([styled_button(
        "🔙 BACK TO CATEGORIES",
        style="primary",
        callback_data="help_cmd",
    )])
    rows.append([
        styled_button("🏠 HOME", style="success", callback_data="start_home"),
        styled_button("✖ CLOSE", style="danger", callback_data="ctrl_close"),
    ])
    return InlineKeyboardMarkup(rows)

def command_help_text(command):
    item = HELP_COMMANDS.get(command)
    if not item:
        return "Help details are not available for this command."
    title, category, usage, description, permission, example = item
    return (
        f"<b>{stylize(title)}</b>\n"
        f"<i>{stylize('Category')}: {stylize(category)}</i>\n\n"
        f"<b>{stylize('Usage')}</b>\n<code>{escape(usage)}</code>\n\n"
        f"<b>{stylize('What it does')}</b>\n{escape(stylize(description))}\n\n"
        f"<b>{stylize('Permissions / Notes')}</b>\n{escape(stylize(permission))}\n\n"
        f"<b>{stylize('Example')}</b>\n<code>{escape(example)}</code>"
    )


def command_help_keyboard(page=0):
    from math import ceil

    keys = list(HELP_COMMANDS)
    page_size = 10
    pages = max(1, ceil(len(keys) / page_size))
    page = max(0, min(int(page), pages - 1))
    selected = keys[page * page_size:(page + 1) * page_size]

    rows = []
    for index in range(0, len(selected), 2):
        row = []
        for key in selected[index:index + 2]:
            row.append(styled_button(
                stylize(HELP_COMMANDS[key][0]),
                callback_data=f"help_item_{key}",
            ))
        rows.append(row)

    navigation = []
    if page > 0:
        navigation.append(styled_button(
            "⬅️ Previous", callback_data=f"help_page_{page - 1}"
        ))
    navigation.append(styled_button(
        f"📖 {page + 1}/{pages}", callback_data="help_page_info"
    ))
    if page < pages - 1:
        navigation.append(styled_button(
            "Next ➡️", callback_data=f"help_page_{page + 1}"
        ))
    rows.append(navigation)
    rows.append([styled_button("🔙 BACK TO CATEGORIES", callback_data="help_cmd")])
    rows.append([
        styled_button("🏠 Home", callback_data="start_home"),
        styled_button("✖ Close", callback_data="ctrl_close", style="danger"),
    ])
    return InlineKeyboardMarkup(rows)
