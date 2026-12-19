"""Grounded customer answers, with safe local responses when Gemini is unavailable."""

import logging

from app.core.config import GEMINI_API_KEY, GEMINI_MODEL

log = logging.getLogger(__name__)


def _shipping_answer(question, passages, personal_delay):
    context = " ".join(p["text"] for p in passages).casefold()
    parts = []
    if "processed" in context:
        parts.append("Orders are usually processed within 1–2 business days.")
    if "3–5 business days" in context:
        parts.append("Standard US shipping takes 3–5 business days after dispatch; the delivery estimate starts once the order has been dispatched.")
    if "tracking link" in context:
        parts.append("A tracking link is emailed after dispatch. I can’t see your order’s individual dispatch or tracking status here.")
    if "costs $5.95" in context:
        parts.append("Standard shipping costs $5.95, and orders over $50 ship free within the contiguous United States.")
    answer = " ".join(parts) or passages[0]["text"].strip()
    if personal_delay:
        answer += " I can’t see live tracking for your individual order. If it is outside that window, share the order number and checkout email with support, or ask me to connect you with a human agent."
    return answer


def _fallback(question, passages):
    text = question.casefold().replace("’", "'")
    shipping_related = any(
        word in text
        for word in ("ship", "deliver", "arriv", "receive", "order", "package", "parcel", "dispatch", "delay", "late")
    )
    personal_order = any(word in text for word in ("my order", "my package", "my parcel", "my delivery"))
    missing_delivery = any(word in text for word in ("didn't get", "did not get", "haven't received", "have not received", "not received", "never received"))
    personal_delay = shipping_related and (personal_order and any(word in text for word in ("delay", "late", "where", "status", "didn't get", "not received")) or missing_delivery)
    if shipping_related and any("shipping" in p.get("section", "").casefold() for p in passages):
        # General policy guidance is answerable even when the customer also
        # mentions their own order. Offer the private lookup path without opening
        # an unsolicited ticket; an explicit handoff can still use normal support.
        return _shipping_answer(question, passages, personal_delay), False
    if passages:
        best = passages[0]
        return f"{best['text'].strip()}\n\nSource: [{best['source']}]", False
    return (
        "I couldn’t find this information in Acme’s support knowledge base. I can connect you with our support team to help.",
        True,
    )


def respond(question, history, passages):
    """Return the existing (answer, confidence, sources, escalated) API contract."""
    if not passages:
        answer, escalated = _fallback(question, passages)
        return answer, 0.0, [], escalated

    confidence = max(float(p.get("confidence", 0.0)) for p in passages)
    sources = sorted({p["source"] for p in passages if p.get("source")})
    fallback_answer, needs_human = _fallback(question, passages)

    if not GEMINI_API_KEY:
        return fallback_answer, confidence, sources, needs_human

    context = "\n\n".join(
        f"Source: {p.get('source')} | Section: {p.get('section')}\n{p['text']}" for p in passages
    )
    recent = "\n".join(f"{m.get('role', 'user')}: {m.get('content', '')}" for m in history[-6:])
    prompt = f"""You are Acme's customer support assistant. Respond naturally and concisely to the latest question.
Use only the supplied Acme passages for company facts and policies. Do not invent order status, tracking events, dates, or policies.
For shipping estimates, include processing (1–2 business days) when relevant and explain that the 3–5 business day transit estimate starts after dispatch.
If this is an individual order delay/status question, explain that you cannot see the order and ask for the order number and checkout email for support.
Answer follow-ups using conversation context, but prioritize the latest question. Cite the source filename used.

Conversation:\n{recent}\n\nKnowledge passages:\n{context}\n\nLatest customer question: {question}
"""
    try:
        from google import genai
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
        answer = (response.text or "").strip()
        if answer:
            if not any(f"[{source}]" in answer for source in sources):
                answer += "\n\nSource: " + ", ".join(f"[{source}]" for source in sources)
            # Existing tuple contract has one escalation flag. Deterministic policy
            # decides handoff so model wording cannot create unnecessary tickets.
            return answer, confidence, sources, needs_human
    except Exception:
        log.exception("Gemini response generation failed; using grounded local answer")

    return fallback_answer, confidence, sources, needs_human
