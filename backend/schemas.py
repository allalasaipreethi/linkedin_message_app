from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class MessageIn(BaseModel):
    conversation_id: Optional[str] = None
    text: str
    attachments: Optional[List[dict]] = []
    reply_to_id: Optional[str] = None

class MessageOut(BaseModel):
    id: str = Field(..., alias="_id")
    conversation_id: str
    sender_id: str
    text: str
    created_at: datetime
    updated_at: datetime

class CreateConversationIn(BaseModel):
    participant_ids: List[str]
    title: Optional[str] = None
    is_group: Optional[bool] = False
