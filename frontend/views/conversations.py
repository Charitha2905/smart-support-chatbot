import streamlit as st
from api_client import APIError, SupportAPI
from ui.components import page_header, render_message


def render_conversations(api: SupportAPI):
    page_header("YOUR WORKSPACE", "Conversations", "Pick up where you left off. Your chat history is saved to your account.")
    try:
        conversations = api.get("/api/conversations")
    except APIError as exc:
        st.error(str(exc)); return
    if not conversations:
        st.info("No conversations yet. Start a chat and it will appear here."); return
    choices = {f"{(item.get('last_message') or 'New conversation')[:65]} · {item.get('updated_at','')[:16]}": item["id"] for item in conversations}
    labels = list(choices)
    selected = st.selectbox("Conversation history", labels, label_visibility="collapsed")
    if selected:
        try:
            detail = api.get(f"/api/conversations/{choices[selected]}")
            if st.button("Continue this conversation", type="primary"):
                st.session_state.conversation_id = choices[selected]
                st.session_state.messages = [{"role": m["role"], "content": m["content"],
                    "sources": [s for s in (m.get("sources") or "").split(",") if s],
                    "confidence": m.get("confidence"), "references": m.get("references", [])} for m in detail["messages"]]
                st.session_state.view = "Chat"
                st.rerun()
            with st.container(border=True):
                for message in detail["messages"]:
                    render_message({"role": message["role"], "content": message["content"],
                        "sources": [s for s in (message.get("sources") or "").split(",") if s],
                        "confidence": message.get("confidence"), "references": message.get("references", [])})
        except APIError as exc:
            st.error(str(exc))
