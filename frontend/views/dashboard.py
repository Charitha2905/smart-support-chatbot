import pandas as pd
import streamlit as st
from api_client import APIError, SupportAPI
from ui.components import page_header


def _chart_frame(values: dict, label: str):
    return pd.DataFrame({label: list(values.values())}, index=[str(k).replace("_", " ").title() for k in values])


def render_dashboard(api: SupportAPI):
    page_header("ACME · OPERATIONS", "Support dashboard", "A live view of customer activity, ticket health, and AI-assisted support.")
    try:
        data = api.get("/api/admin/dashboard")
    except APIError as exc:
        st.error(f"Could not load dashboard data: {exc}"); return
    tickets = data.get("tickets", {})
    priorities = data.get("ticket_priorities", {})
    metrics = [("Customers", data.get("customers", 0)), ("Total tickets", data.get("total_tickets", 0)),
               ("Open tickets", tickets.get("open", 0)), ("Resolved", tickets.get("resolved", 0)),
               ("Urgent", priorities.get("urgent", 0)), ("High priority", priorities.get("high", 0))]
    for offset in (0, 3):
        cols = st.columns(3)
        for col, (label, value) in zip(cols, metrics[offset:offset + 3]):
            col.metric(label, value)
    st.markdown("### Ticket distribution")
    chart1, chart2 = st.columns(2)
    with chart1, st.container(border=True):
        st.markdown("**By status**")
        st.bar_chart(_chart_frame({key: tickets.get(key, 0) for key in ("open", "in_progress", "resolved", "closed")}, "Tickets"), color="#8888ff")
    with chart2, st.container(border=True):
        st.markdown("**By priority**")
        st.bar_chart(_chart_frame({key: priorities.get(key, 0) for key in ("urgent", "high", "normal", "low")}, "Tickets"), color="#59a9ef")
    ai = data.get("ai", {})
    st.markdown("### AI service activity")
    ai_cols = st.columns(3)
    ai_cols[0].metric("Conversations", data.get("conversations", 0))
    ai_cols[1].metric("Assistant answers", ai.get("assistant_answers", 0))
    ai_cols[2].metric("Human escalations", ai.get("human_escalations", 0), f"{ai.get('escalation_rate', 0):.0%} of assistant answers")
    st.markdown("### Recent tickets")
    recent = data.get("recent_tickets", [])
    if recent:
        st.dataframe(recent, use_container_width=True, hide_index=True, column_config={
            "ticket_key": "Reference", "subject": "Subject", "status": "Status", "priority": "Priority", "created_at": "Created"})
    else:
        st.info("No tickets have been created yet.")
    st.markdown("### Customer activity")
    activity = data.get("customer_activity", [])
    if activity:
        st.dataframe(activity, use_container_width=True, hide_index=True, column_config={
            "full_name": "Customer", "email": "Email", "created_at": "Joined", "conversations": "Conversations", "tickets": "Tickets", "last_active": "Last active"})
    else:
        st.info("No customer activity to show yet.")
    complaints = data.get("common_complaints", [])
    if complaints:
        with st.expander("Most common ticket subjects"):
            st.dataframe(complaints, use_container_width=True, hide_index=True)
