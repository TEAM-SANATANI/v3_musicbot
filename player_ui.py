
import html



UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
LOWER = "abcdefghijklmnopqrstuvwxyz"

# Unicode small-cap alphabet used consistently across bot-generated UI text.
SMALL_CAPS = "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡˣʏᴢ"
FONT_MAP = str.maketrans(UPPER + LOWER, SMALL_CAPS + SMALL_CAPS)


def stylize(text):
    """Convert English text and digits into Adisha Music font."""
    return str(text).translate(FONT_MAP)



def format_duration(seconds):
    try:
        seconds = int(float(seconds or 0))
    except (TypeError, ValueError):
        return "00:00"

    seconds = max(0, seconds)

    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)

    if hours:
        return f"{hours:02}:{minutes:02}:{seconds:02}"

    return f"{minutes:02}:{seconds:02}"



def progress_bar(elapsed, duration, length=10):
    try:
        elapsed = max(0, float(elapsed or 0))
        duration = max(0, float(duration or 0))
    except (TypeError, ValueError):
        elapsed = 0
        duration = 0

    if duration <= 0:
        return "──────────"

    progress = min(elapsed / duration, 1)
    filled = min(length, int(progress * length))

    return "━" * filled + "─" * (length - filled)


def progress_button_text(elapsed, duration):
    elapsed_text = format_duration(elapsed)
    duration_text = format_duration(duration)
    bar = progress_bar(elapsed, duration, length=8)

    return f"{elapsed_text} {bar} {duration_text}"



def add_requester(track, user):
    item = dict(track)

    if not user:
        return item

    item["requested_by"] = user.id

    first_name = user.first_name or "Group member"

    if user.last_name:
        first_name += f" {user.last_name}"

    item["requested_by_name"] = first_name
    item["requested_by_username"] = user.username

    return item


def requester_html(track):
    name = html.escape(
        str(track.get("requested_by_name", "Group member"))
    )

    user_id = track.get("requested_by")
    username = track.get("requested_by_username")

    if user_id:
        if username:
            url = f"https://t.me/{username}"
        else:
            url = f"tg://user?id={user_id}"

        return f'<a href="{url}">{name}</a>'

    return name



def now_playing_caption(
    track,
    elapsed=0,
    loop_mode="off",
    shuffle=False,
):
    if not isinstance(track, dict):
        track = {}

    title = html.escape(
        str(track.get("title", "Unknown Track"))
    )

    duration = track.get("duration_text") or format_duration(
        track.get("duration", 0)
    )

    channel = html.escape(
        str(track.get("channel", "YouTube"))
    )

    requester = requester_html(track)

    url = track.get("webpage_url") or track.get("url") or ""
    safe_url = html.escape(str(url), quote=True)

    if safe_url.startswith(("https://", "http://")):
        title_text = f'<a href="{safe_url}">{title}</a>'
    else:
        title_text = title

    return (
        f"<b>🎧 {stylize('ADISHA MUSIC')}</b>\n"
        f"<i>{stylize('NOW PLAYING')}</i>\n\n"
        f"🎵 <b>{title_text}</b>\n\n"
        f"⏱ <b>{stylize('Duration')}:</b> {html.escape(str(duration))}\n"
        f"📡 <b>{stylize('Source')}:</b> {channel}\n"
        f"👤 <b>{stylize('Requested By')}:</b> {requester}"
    )



def queue_track_caption(track, position=None):
    if not isinstance(track, dict):
        track = {}

    title = html.escape(str(track.get("title", "Unknown Track")))
    duration = track.get("duration_text") or format_duration(
        track.get("duration", 0)
    )
    requester = requester_html(track)
    position_text = f"#{position}" if position is not None else "#?"

    return (
        f"🔹 <b>{stylize('ADDED TO QUEUE AT')} "
        f"<code>{position_text}</code></b>\n\n"
        f"◯ <b>{stylize('TITLE')} :</b> {title}\n"
        f"◯ <b>{stylize('DURATION')} :</b> "
        f"{html.escape(str(duration))}\n"
        f"◯ <b>{stylize('BY')} :</b> {requester}"
    )
