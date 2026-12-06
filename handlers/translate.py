import logging
import re
from html import escape

from gpytranslate import Translator
from pyrogram import filters
from pyrogram.enums import ParseMode

LOGGER = logging.getLogger(__name__)
translator = Translator()

# Common language names and aliases. Google Translate also accepts language
# codes for its wider language catalogue.
LANGUAGE_ALIASES = {
    "auto": "auto", "detect": "auto",
    "english": "en", "hindi": "hi", "हिंदी": "hi",
    "urdu": "ur", "اردو": "ur",
    "arabic": "ar", "عربي": "ar",
    "bengali": "bn", "বাংলা": "bn",
    "punjabi": "pa", "ਪੰਜਾਬੀ": "pa", "ਪੰਜਾਬੀ": "pa",
    "gujarati": "gu", "ગુજરાતી": "gu",
    "marathi": "mr", "मराठी": "mr",
    "tamil": "ta", "தமிழ்": "ta",
    "telugu": "te", "తెలుగు": "te",
    "kannada": "kn", "ಕನ್ನಡ": "kn",
    "malayalam": "ml", "മലയാളം": "ml",
    "nepali": "ne", "नेपाली": "ne",
    "sanskrit": "sa", "संस्कृतम्": "sa",
    "french": "fr", "german": "de", "spanish": "es",
    "portuguese": "pt", "russian": "ru", "chinese": "zh-CN",
    "japanese": "ja", "korean": "ko", "italian": "it",
    "turkish": "tr", "indonesian": "id", "thai": "th",
    "vietnamese": "vi", "persian": "fa", "hebrew": "iw",
    "dutch": "nl", "polish": "pl", "ukrainian": "uk",
    "swahili": "sw", "filipino": "tl", "greek": "el",
}

def _language(value):
    value = (value or "en").strip()
    return LANGUAGE_ALIASES.get(value.casefold(), value)

def _extract_text(message):
    reply = message.reply_to_message
    if reply:
        return reply.text or reply.caption
    text = message.text or message.caption or ""
    parts = text.split(maxsplit=1)
    return parts[1].strip() if len(parts) > 1 else ""

def _parse_request(message):
    raw = (message.text or message.caption or "").split(maxsplit=1)
    argument = raw[1].strip() if len(raw) > 1 else ""
    source = "auto"
    target = "en"

    # Syntax: /tr source//target text
    if argument and "//" in argument.split(maxsplit=1)[0]:
        pair, _, inline_text = argument.partition(" ")
        source_name, target_name = pair.split("//", 1)
        source, target = _language(source_name), _language(target_name)
        text = inline_text.strip() or (
            (message.reply_to_message.text or message.reply_to_message.caption)
            if message.reply_to_message else ""
        )
    elif argument:
        parts = argument.split(maxsplit=1)
        target = _language(parts[0])
        text = parts[1].strip() if len(parts) > 1 else (
            (message.reply_to_message.text or message.reply_to_message.caption)
            if message.reply_to_message else ""
        )
    else:
        text = _extract_text(message)

    return source, target, text

def register_translate_handlers(app):
    @app.on_message(filters.command(["tr", "translate"], prefixes=[".", "/"]))
    async def translate_cmd(client, message):
        source, target, text = _parse_request(message)
        if not text:
            return await message.reply_text(
                "🌐 <b>TRANSLATE</b>\n\n"
                "Reply to a message:\n<code>/tr hi</code>\n\n"
                "Translate text directly:\n<code>/tr hi Good morning</code>\n\n"
                "Choose source and target:\n<code>/tr auto//fr Hello</code>\n\n"
                "Use any Google Translate language name or language code.",
                parse_mode=ParseMode.HTML,
            )

        if len(text) > 4500:
            return await message.reply_text("Please keep the text under 4,500 characters.")

        status = await message.reply_text("🌐 Translating…")
        try:
            result = await translator.translate(
                text,
                sourcelang=source,
                targetlang=target,
            )
            translated = getattr(result, "text", None) or str(result)
            await status.edit_text(
                f"🌐 <b>Translation</b> <code>{source}</code> → <code>{target}</code>\n\n"
                f"{escape(str(translated))}",
                parse_mode=ParseMode.HTML,
            )
        except Exception as exc:
            LOGGER.exception("Translation failed")
            await status.edit_text(
                "❌ Translation failed. Check the language name/code and try again.\n"
                f"<code>{escape(str(exc)[:350])}</code>",
                parse_mode=ParseMode.HTML,
            )
