import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.rate_limiter import enforce_ai_rate_limit
from app.core.security import get_current_user, sanitize_text
from app.database.session import SessionLocal, get_db
from app.models import ChatConversation, ChatMessage, User, UserAISettings
from app.schemas.chat import ChatConversationOut, ChatMessageRequest
from app.services.career_assistant import build_candidate_context, generate_chat_reply, stream_chat_reply

router = APIRouter(prefix="/chat", tags=["AI Career Mentor"])


@router.get("/conversations", response_model=List[ChatConversationOut])
def list_conversations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(ChatConversation)
        .filter(ChatConversation.user_id == current_user.id)
        .order_by(ChatConversation.updated_at.desc())
        .all()
    )


@router.get("/conversations/{conversation_id}", response_model=ChatConversationOut)
def get_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(ChatConversation)
        .filter(ChatConversation.id == conversation_id, ChatConversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return conv


@router.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(ChatConversation)
        .filter(ChatConversation.id == conversation_id, ChatConversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    db.delete(conv)
    db.commit()
    return {"message": "Conversation deleted."}


@router.post("/message", dependencies=[Depends(enforce_ai_rate_limit)])
def send_message(
    payload: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    clean_msg = sanitize_text(payload.message, max_length=6000)
    if payload.conversation_id:
        conv = (
            db.query(ChatConversation)
            .filter(ChatConversation.id == payload.conversation_id, ChatConversation.user_id == current_user.id)
            .first()
        )
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found.")
    else:
        title = clean_msg[:60] + ("..." if len(clean_msg) > 60 else "")
        conv = ChatConversation(user_id=current_user.id, title=title or "Career Mentor Session")
        db.add(conv)
        db.flush()

    history = [{"role": m.role, "content": m.content} for m in conv.messages]
    user_row = ChatMessage(
        conversation_id=conv.id,
        role="user",
        content=clean_msg,
        suggested_questions=[],
        provider_used="user",
    )
    db.add(user_row)
    db.flush()

    ai_cfg = db.query(UserAISettings).filter(UserAISettings.user_id == current_user.id).first()
    reply = generate_chat_reply(db, current_user, clean_msg, history, user_settings=ai_cfg)

    assistant_row = ChatMessage(
        conversation_id=conv.id,
        role="assistant",
        content=reply["content"],
        suggested_questions=reply["suggested_questions"],
        provider_used=reply["provider_used"],
        tokens_used=reply.get("tokens_used", 0),
    )
    db.add(assistant_row)
    db.commit()
    db.refresh(conv)
    return ChatConversationOut.model_validate(conv)


@router.post("/stream", dependencies=[Depends(enforce_ai_rate_limit)])
async def stream_message(
    payload: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    clean_msg = sanitize_text(payload.message, max_length=6000)
    if payload.conversation_id:
        conv = (
            db.query(ChatConversation)
            .filter(ChatConversation.id == payload.conversation_id, ChatConversation.user_id == current_user.id)
            .first()
        )
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found.")
    else:
        title = clean_msg[:60] + ("..." if len(clean_msg) > 60 else "")
        conv = ChatConversation(user_id=current_user.id, title=title or "Career Mentor Session")
        db.add(conv)
        db.flush()

    history = [{"role": m.role, "content": m.content} for m in conv.messages]
    user_row = ChatMessage(
        conversation_id=conv.id,
        role="user",
        content=clean_msg,
        suggested_questions=[],
        provider_used="user",
    )
    db.add(user_row)
    db.commit()
    db.refresh(conv)

    ai_cfg = db.query(UserAISettings).filter(UserAISettings.user_id == current_user.id).first()
    ctx = build_candidate_context(db, current_user)
    target_role = (ctx["target_roles"][0] if ctx["target_roles"] else "my target role")
    suggestions = [
        f"How can I tailor my resume for {target_role} without inventing experience?",
        "What are the highest-leverage gaps in my current profile?",
        f"Quiz me on 3 realistic interview questions for {target_role}.",
    ]
    messages_for_llm = history + [{"role": "user", "content": clean_msg}]
    conv_id = conv.id

    async def event_stream():
        yield f"data: {json.dumps({'type': 'meta', 'conversation_id': conv_id})}\n\n"
        full_chunks = []
        provider_used = "demo-grounded-mentor"
        async for ev_type, val in stream_chat_reply(db, current_user, messages_for_llm, ai_cfg):
            if ev_type == "delta":
                full_chunks.append(val)
                yield f"data: {json.dumps({'type': 'delta', 'content': val})}\n\n"
            elif ev_type == "provider":
                provider_used = val

        full_text = "".join(full_chunks).strip()
        if full_text:
            persist_db = SessionLocal()
            try:
                assistant_row = ChatMessage(
                    conversation_id=conv_id,
                    role="assistant",
                    content=full_text,
                    suggested_questions=suggestions,
                    provider_used=provider_used,
                    tokens_used=0,
                )
                persist_db.add(assistant_row)
                persist_db.commit()
            finally:
                persist_db.close()
        yield f"data: {json.dumps({'type': 'done', 'conversation_id': conv_id, 'provider_used': provider_used, 'suggested_questions': suggestions})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
