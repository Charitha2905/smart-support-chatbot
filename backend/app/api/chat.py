import uuid
import json
import logging
from fastapi import APIRouter, Depends, HTTPException
from app.api.deps import current_user
from app.database import connect, as_dict
from app.schemas import ChatRequest
from app.services.assistant import respond
from app.services.ticket_service import create_ticket

router = APIRouter(prefix="/api", tags=["chat"])
log = logging.getLogger(__name__)


@router.post("/chat")
def chat(body: ChatRequest, user=Depends(current_user)):
    cid = body.conversation_id or str(uuid.uuid4())
    with connect() as db:
        conversation = db.execute("SELECT id FROM conversations WHERE id=? AND user_id=?", (cid, user["id"])).fetchone()
        if body.conversation_id and not conversation:
            raise HTTPException(404, "Conversation not found")
        if not conversation:
            db.execute("INSERT INTO conversations(id,user_id,customer_name,customer_email) VALUES(?,?,?,?)",
                       (cid, user["id"], user["full_name"], user["email"]))
        db.execute("INSERT INTO messages(conversation_id,role,content) VALUES(?,?,?)", (cid, "user", body.message.strip()))
        rows = db.execute("SELECT role,content FROM messages WHERE conversation_id=? ORDER BY id DESC LIMIT 12", (cid,)).fetchall()
    history = [as_dict(r) for r in reversed(rows[:-1])]
    from app.main import knowledge_base
    passages = knowledge_base.search(body.message) if knowledge_base else []
    log.info("Chat retrieval chunks=%d matched=%d sections=%s", len(knowledge_base.chunks) if knowledge_base else 0,
             len(passages), sorted({p.get("section", "") for p in passages}))
    reply, confidence, sources, escalated = respond(body.message, history, passages)
    references = [{"source": p["source"], "section": p.get("section", ""), "excerpt": p["text"],
                   "confidence": round(p.get("confidence", confidence), 3),
                   "retrieval": p.get("retrieval", "lexical")} for p in passages]
    ticket = None
    if escalated:
        ticket = create_ticket(user=user, conversation_id=cid,
                               subject=f"AI handoff: {body.message.strip()[:140]}", description=body.message.strip())
        reply += f" Your reference is **{ticket['ticket_key']}** (priority: {ticket['priority']})."
    with connect() as db:
        db.execute("INSERT INTO messages(conversation_id,role,content,confidence,sources,reference_text) VALUES(?,?,?,?,?,?)",
                   (cid, "assistant", reply, confidence, ",".join(sources), json.dumps(references)))
        db.execute("UPDATE conversations SET updated_at=datetime('now') WHERE id=?", (cid,))
    return {"conversation_id": cid, "reply": reply, "sources": sources, "confidence": round(confidence, 3),
            "references": references, "escalated": escalated,
            "ticket": {"ticket_key": ticket["ticket_key"], "priority": ticket["priority"], "status": ticket["status"]} if ticket else None}


@router.get("/conversations")
def list_conversations(user=Depends(current_user)):
    with connect() as db:
        rows = db.execute("SELECT c.id,c.created_at,c.updated_at,(SELECT content FROM messages m WHERE m.conversation_id=c.id ORDER BY m.id DESC LIMIT 1) last_message FROM conversations c WHERE c.user_id=? ORDER BY c.updated_at DESC LIMIT 100", (user["id"],)).fetchall()
    return [as_dict(r) for r in rows]


@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str, user=Depends(current_user)):
    with connect() as db:
        conv = db.execute("SELECT id,created_at,updated_at FROM conversations WHERE id=? AND user_id=?", (conversation_id, user["id"])).fetchone()
        if not conv:
            raise HTTPException(404, "Conversation not found")
        messages = db.execute("SELECT role,content,confidence,sources,reference_text,created_at FROM messages WHERE conversation_id=? ORDER BY id", (conversation_id,)).fetchall()
    result = [as_dict(r) for r in messages]
    for message in result:
        try:
            message["references"] = json.loads(message.pop("reference_text") or "[]")
        except (ValueError, TypeError):
            message["references"] = []
    return {"conversation": as_dict(conv), "messages": result}
