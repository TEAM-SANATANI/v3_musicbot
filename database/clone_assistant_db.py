import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from config import API_HASH
from database.mongodb import database

assistant_col = database["clone_assistants"]

_KEY = base64.urlsafe_b64encode(
    hashlib.sha256(
        ("v3_music_clone_assistant_sessions:" + API_HASH).encode("utf-8")
    ).digest()
)
_CIPHER = Fernet(_KEY)


def _encrypt(session_string: str) -> str:
    return _CIPHER.encrypt(session_string.strip().encode("utf-8")).decode("ascii")


def _decrypt(value: str) -> str:
    try:
        return _CIPHER.decrypt(value.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError, TypeError):
        raise RuntimeError("Stored clone assistant session could not be decrypted.")


async def save_clone_assistant(slot: int, session_string: str, user_id: int, account_id: int):
    if slot < 1 or slot > 5:
        raise ValueError("Assistant slot must be between 1 and 5.")
    duplicate = await assistant_col.find_one(
        {"telegram_user_id": int(account_id), "_id": {"$ne": slot}}
    )
    if duplicate:
        raise ValueError("Each clone must use a different assistant account.")
    encrypted = _encrypt(session_string)
    await assistant_col.update_one(
        {"_id": slot},
        {"$set": {
            "encrypted_session": encrypted,
            "updated_by": int(user_id),
            "telegram_user_id": int(account_id),
        }},
        upsert=True,
    )


async def get_clone_assistant(slot: int):
    data = await assistant_col.find_one({"_id": int(slot)})
    if not data or not data.get("encrypted_session"):
        return None
    return _decrypt(data["encrypted_session"])


async def get_clone_assistant_slots():
    data = await assistant_col.find(
        {},
        {"_id": 1},
    ).to_list(length=5)
    return {int(item["_id"]) for item in data}


async def delete_clone_assistant(slot: int):
    await assistant_col.delete_one({"_id": int(slot)})


async def list_clone_assistants():
    data = await assistant_col.find(
        {},
        {"_id": 1},
    ).to_list(length=5)
    return {int(item["_id"]) for item in data}
