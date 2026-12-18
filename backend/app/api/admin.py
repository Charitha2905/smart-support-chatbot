from fastapi import APIRouter, Depends
from app.api.deps import admin_user
from app.database import connect, as_dict

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(admin_user)])


@router.get("/dashboard")
def dashboard():
    with connect() as db:
        users = db.execute("SELECT COUNT(*) FROM users WHERE role='customer'").fetchone()[0]
        conversations = db.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
        tickets = {r["status"]: r["n"] for r in db.execute("SELECT status,COUNT(*) n FROM tickets GROUP BY status").fetchall()}
        total_tickets = db.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
        priorities = {r["priority"]: r["n"] for r in db.execute("SELECT priority,COUNT(*) n FROM tickets GROUP BY priority").fetchall()}
        answers = db.execute("SELECT COUNT(*) total,AVG(confidence) avg FROM messages WHERE role='assistant'").fetchone()
        escalations = db.execute("SELECT COUNT(*) n FROM tickets WHERE subject LIKE 'AI handoff:%'").fetchone()[0]
        rows = db.execute("SELECT lower(subject) subject,COUNT(*) n FROM tickets GROUP BY lower(subject) ORDER BY n DESC LIMIT 8").fetchall()
        recent = db.execute("SELECT ticket_key,subject,status,priority,created_at FROM tickets ORDER BY created_at DESC LIMIT 10").fetchall()
        activity = db.execute("""SELECT u.full_name,u.email,u.created_at,
          COUNT(DISTINCT c.id) conversations,COUNT(DISTINCT t.id) tickets,
          MAX(c.updated_at) last_active
          FROM users u LEFT JOIN conversations c ON c.user_id=u.id LEFT JOIN tickets t ON t.user_id=u.id
          WHERE u.role='customer' GROUP BY u.id ORDER BY COALESCE(MAX(c.updated_at),u.created_at) DESC LIMIT 10""").fetchall()
    return {"customers": users, "conversations": conversations, "tickets": {"open": tickets.get("open", 0), "in_progress": tickets.get("in_progress", 0), "resolved": tickets.get("resolved", 0), "closed": tickets.get("closed", 0)},
            "total_tickets": total_tickets,
            "ticket_priorities": {"urgent": priorities.get("urgent", 0), "high": priorities.get("high", 0), "normal": priorities.get("normal", 0), "low": priorities.get("low", 0)},
            "ai": {"assistant_answers": answers["total"], "mean_retrieval_confidence": round(answers["avg"] or 0, 3), "human_escalations": escalations,
                   "escalation_rate": round(escalations / answers["total"], 3) if answers["total"] else 0},
            "common_complaints": [as_dict(r) for r in rows], "recent_tickets": [as_dict(r) for r in recent],
            "customer_activity": [as_dict(r) for r in activity]}
