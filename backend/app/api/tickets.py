from fastapi import APIRouter, Depends, HTTPException, Query
from app.api.deps import current_user, admin_user
from app.database import connect, as_dict
from app.schemas import TicketRequest, TicketStatusRequest, TicketPriorityRequest
from app.services.ticket_service import create_ticket

router = APIRouter(prefix="/api/tickets", tags=["tickets"])


@router.post("", status_code=201)
def new_ticket(body: TicketRequest, user=Depends(current_user)):
    if body.conversation_id:
        with connect() as db:
            if not db.execute("SELECT 1 FROM conversations WHERE id=? AND user_id=?", (body.conversation_id, user["id"])).fetchone():
                raise HTTPException(404, "Conversation not found")
    return create_ticket(user=user, conversation_id=body.conversation_id, subject=body.subject, description=body.description)


@router.get("")
def list_tickets(status: str | None = Query(default=None, pattern="^(open|in_progress|resolved|closed)$"), user=Depends(current_user)):
    with connect() as db:
        if user["role"] == "admin":
            if status:
                rows = db.execute("SELECT * FROM tickets WHERE status=? ORDER BY created_at DESC LIMIT 500", (status,)).fetchall()
            else:
                rows = db.execute("SELECT * FROM tickets ORDER BY created_at DESC LIMIT 500").fetchall()
        elif status:
            rows = db.execute("SELECT * FROM tickets WHERE user_id=? AND status=? ORDER BY created_at DESC", (user["id"], status)).fetchall()
        else:
            rows = db.execute("SELECT * FROM tickets WHERE user_id=? ORDER BY created_at DESC", (user["id"],)).fetchall()
    return [as_dict(r) for r in rows]


@router.get("/{ticket_key}")
def get_ticket(ticket_key: str, user=Depends(current_user)):
    with connect() as db:
        row = db.execute("SELECT * FROM tickets WHERE ticket_key=? AND (?='admin' OR user_id=?)", (ticket_key, user["role"], user["id"])).fetchone()
    if not row:
        raise HTTPException(404, "Ticket not found")
    return as_dict(row)


@router.patch("/{ticket_key}/status")
def set_status(ticket_key: str, body: TicketStatusRequest, user=Depends(admin_user)):
    with connect() as db:
        cur = db.execute("UPDATE tickets SET status=?,updated_at=datetime('now') WHERE ticket_key=?", (body.status, ticket_key))
        if not cur.rowcount:
            raise HTTPException(404, "Ticket not found")
        return as_dict(db.execute("SELECT * FROM tickets WHERE ticket_key=?", (ticket_key,)).fetchone())


@router.patch("/{ticket_key}/priority")
def set_priority(ticket_key: str, body: TicketPriorityRequest, user=Depends(admin_user)):
    with connect() as db:
        cur = db.execute("UPDATE tickets SET priority=?,updated_at=datetime('now') WHERE ticket_key=?", (body.priority, ticket_key))
        if not cur.rowcount:
            raise HTTPException(404, "Ticket not found")
        return as_dict(db.execute("SELECT * FROM tickets WHERE ticket_key=?", (ticket_key,)).fetchone())
