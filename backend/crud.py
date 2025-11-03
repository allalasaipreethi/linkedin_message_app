from bson import ObjectId
from datetime import datetime
from db import conversations_coll, messages_coll
from typing import List, Optional

def obj_to_str(d: dict) -> dict:
    """Convert any ObjectId fields to str recursively."""
    result = {}
    for k, v in d.items():
        if isinstance(v, ObjectId):
            result[k] = str(v)
        elif isinstance(v, dict):
            result[k] = obj_to_str(v)
        else:
            result[k] = v
    return result

async def create_conversation(participant_ids: List[str], title: str=None, is_group: bool=False):
    now = datetime.utcnow()
    doc = {
        "participant_ids": participant_ids,
        "title": title,
        "is_group": is_group,
        "last_message": None,
        "unread_counts": {p: 0 for p in participant_ids},
        "created_at": now,
        "updated_at": now,
    }
    res = await conversations_coll.insert_one(doc)
    doc["_id"] = str(res.inserted_id)
    return doc

async def get_conversations_for_user(user_id: str, limit=50):
    cursor = conversations_coll.find({"participant_ids": user_id}).sort("updated_at", -1).limit(limit)
    results = []
    async for c in cursor:
        c["_id"] = str(c["_id"])
        results.append(c)
    return results

async def create_message(conversation_id: str, sender_id: str, text: str,
                         attachments=None, reply_to_id: Optional[str]=None):
    now = datetime.utcnow()
    m = {
        "conversation_id": ObjectId(conversation_id),
        "sender_id": sender_id,
        "text": text,
        "attachments": attachments or [],
        "created_at": now,
        "updated_at": now,
    }
    res = await messages_coll.insert_one(m)
    m["_id"] = str(res.inserted_id)
    m["conversation_id"] = conversation_id  # convert back to string for API response

    await conversations_coll.update_one(
        {"_id": ObjectId(conversation_id)},
        {"$set": {
            "last_message": {"text": text[:100], "sender_id": sender_id, "created_at": now},
            "updated_at": now
        }}
    )
    return m

async def get_messages(conversation_id: str, limit=50):
    cursor = messages_coll.find({"conversation_id": ObjectId(conversation_id)}).sort("created_at", 1).limit(limit)
    messages = []
    async for m in cursor:
        m["_id"] = str(m["_id"])
        m["conversation_id"] = str(m["conversation_id"])
        messages.append(m)
    return messages
