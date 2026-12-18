import re
from app.database import connect, as_dict


def classify_priority(text: str) -> str:
    value = text.lower()
    if re.search(r"\b(urgent|chargeback|fraud|stolen|safety|injur|allergic|data breach)\b", value):
        return "urgent"
    if re.search(r"\b(damaged|broken|wrong item|missing|late|refund|cancel|payment)\b", value):
        return "high"
    if re.search(r"\b(question|how do|where can|information)\b", value):
        return "low"
    return "normal"


def create_ticket(*, user, conversation_id, subject, description, priority=None):
    level = priority or classify_priority(subject + " " + description)
    with connect() as db:
        cur = db.execute("INSERT INTO tickets(user_id,conversation_id,customer_name,customer_email,subject,description,priority) VALUES(?,?,?,?,?,?,?)",
                         (user["id"], conversation_id, user["full_name"], user["email"], subject, description, level))
        ticket_id = cur.lastrowid
        key = f"ACM-{ticket_id:06d}"
        db.execute("UPDATE tickets SET ticket_key=? WHERE id=?", (key, ticket_id))
        return as_dict(db.execute("SELECT * FROM tickets WHERE id=?", (ticket_id,)).fetchone())
