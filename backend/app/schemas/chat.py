from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class ChatMessageRequest(BaseModel):
    conversation_id: Optional[int] = None
    message: str = Field(..., min_length=1, max_length=6000)


class ChatMessageOut(BaseModel):
    id: int
    conversation_id: int
    role: str
    content: str
    suggested_questions: List[str]
    provider_used: str
    tokens_used: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatConversationOut(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    messages: List[ChatMessageOut] = []

    model_config = {"from_attributes": True}
