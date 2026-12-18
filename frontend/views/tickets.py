import streamlit as st
from api_client import APIError, SupportAPI
from ui.components import badge, page_header, ticket_card

STATUS_OPTIONS = ["All statuses", "open", "in_progress", "resolved", "closed"]
PRIORITY_OPTIONS = ["All priorities", "urgent", "high", "normal", "low"]


def render_tickets(api: SupportAPI, is_admin: bool):
    page_header("SUPPORT CENTER", "Tickets", "Track requests, follow the latest status, and keep all the details together.")
    create_tab, list_tab = st.tabs(["Create a ticket", "Ticket list"])
    with create_tab:
        with st.form("new_ticket", clear_on_submit=True):
            subject = st.text_input("Subject", placeholder="A short summary of the issue")
            description = st.text_area("Description", placeholder="Tell us what happened and what you’ve tried…", height=130)
            submit = st.form_submit_button("Create support ticket", type="primary")
        if submit:
            try:
                ticket = api.post("/api/tickets", {"conversation_id": st.session_state.get("conversation_id"), "subject": subject, "description": description})
                st.success(f"Ticket **{ticket['ticket_key']}** created · {ticket['priority'].title()} priority")
            except APIError as exc:
                st.error(str(exc))
    with list_tab:
        f1, f2, f3 = st.columns([1, 1, 1.5])
        status = f1.selectbox("Status", STATUS_OPTIONS, key="ticket_status_filter")
        priority = f2.selectbox("Priority", PRIORITY_OPTIONS, key="ticket_priority_filter")
        query = f3.text_input("Search", placeholder="Reference, subject, description…", key="ticket_search")
        try:
            params = {"status": status} if status != "All statuses" else None
            tickets = api.get("/api/tickets", params=params)
        except APIError as exc:
            st.error(str(exc)); return
        query_lower = query.strip().lower()
        filtered = [t for t in tickets if (priority == "All priorities" or t.get("priority") == priority)
                    and (not query_lower or query_lower in " ".join(str(t.get(k, "")) for k in ("ticket_key", "subject", "description", "customer_name")).lower())]
        st.caption(f"Showing {len(filtered)} of {len(tickets)} ticket(s)")
        if not filtered:
            st.info("No tickets match these filters.")
        for ticket in filtered:
            with st.container(border=True):
                ticket_card(ticket, show_customer=is_admin)
                if is_admin:
                    with st.expander("Manage ticket"):
                        status_col, priority_col, action_col = st.columns([1, 1, 1])
                        new_status = status_col.selectbox("Status", ["open", "in_progress", "resolved", "closed"], index=["open", "in_progress", "resolved", "closed"].index(ticket["status"]), key=f"status-{ticket['ticket_key']}")
                        new_priority = priority_col.selectbox("Priority", ["low", "normal", "high", "urgent"], index=["low", "normal", "high", "urgent"].index(ticket["priority"]), key=f"priority-{ticket['ticket_key']}")
                        if action_col.button("Save", key=f"save-{ticket['ticket_key']}", type="primary"):
                            try:
                                api.patch(f"/api/tickets/{ticket['ticket_key']}/status", {"status": new_status})
                                api.patch(f"/api/tickets/{ticket['ticket_key']}/priority", {"priority": new_priority})
                                st.success("Ticket updated."); st.rerun()
                            except APIError as exc:
                                st.error(str(exc))
                else:
                    st.caption(f"Status {badge(ticket['status'], 'status')}　Priority {badge(ticket['priority'], 'priority')}", unsafe_allow_html=True)

        if not is_admin:
            st.markdown("#### Track a ticket")
            t1, t2 = st.columns([2, 1])
            key = t1.text_input("Ticket reference", placeholder="ACM-000123", label_visibility="collapsed")
            if t2.button("Look up", use_container_width=True) and key.strip():
                try:
                    ticket = api.get(f"/api/tickets/{key.strip().upper()}")
                    st.success(f"{ticket['ticket_key']} · {ticket['subject']} · {ticket['status'].replace('_',' ').title()} · {ticket['priority'].title()} priority")
                except APIError as exc:
                    st.error(str(exc))
