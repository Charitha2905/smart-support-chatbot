"""Reusable presentation helpers for navigation, messages, badges, and ticket cards."""
from html import escape
import streamlit as st


def page_header(section: str, title: str, description: str):
    st.markdown(f'<section class="page-hero"><div class="eyebrow">{escape(section)}</div><h1>{escape(title)}</h1><p>{escape(description)}</p></section>', unsafe_allow_html=True)


def badge(value: str, kind: str):
    safe = escape(str(value).replace("_", " ").title())
    css = "status-" + value if kind == "status" else "priority-" + value
    return f'<span class="ticket-chip {escape(css)}">{safe}</span>'


def ticket_card(ticket: dict, *, show_customer=False):
    key = escape(str(ticket.get("ticket_key", "—")))
    subject = escape(str(ticket.get("subject", "Untitled request")))
    status = badge(ticket.get("status", "open"), "status")
    priority = badge(ticket.get("priority", "normal"), "priority")
    st.markdown(f"**{key}**　{status}　{priority}  \n### {subject}", unsafe_allow_html=True)
    if show_customer and ticket.get("customer_name"):
        st.caption(f"{ticket['customer_name']} · {ticket.get('customer_email') or 'No email'}")
    if ticket.get("description"):
        st.write(ticket["description"])
    st.caption(f"Created {ticket.get('created_at','')[:16].replace('T',' ')}")


def render_message(message: dict):
    role = message.get("role", "assistant")
    with st.chat_message(role, avatar="🧑" if role == "user" else "✳️"):
        st.markdown(message.get("content", ""))
        if message.get("sources"):
            st.markdown("".join(f'<span class="source-badge">▤ {escape(str(source))}</span>' for source in message["sources"]), unsafe_allow_html=True)
        confidence = message.get("confidence")
        if confidence is not None and role == "assistant":
            st.progress(max(0.0, min(1.0, float(confidence))), text=f"Knowledge match · {float(confidence):.0%}")
        for ref in message.get("references", []) or []:
            with st.expander(f"Reference · {ref.get('source','Company knowledge')}"):
                st.caption(f"Retrieved match · {float(ref.get('confidence', 0)):.0%}")
                st.markdown(ref.get("excerpt", ""))
        if message.get("ticket"):
            ticket = message["ticket"]
            st.warning(f"Human support follow-up opened · **{ticket.get('ticket_key','')}** · {ticket.get('priority','normal').title()} priority")
        if message.get("friendly_error"):
            st.info(message["friendly_error"])
