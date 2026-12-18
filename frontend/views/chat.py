import streamlit as st
from api_client import APIError, SupportAPI
from ui.components import page_header, render_message


def render_chat(api: SupportAPI):
    page_header("ACME · CUSTOMER CARE", "How can we help?", "Ask about products, shipping, returns, orders, or warranties.")
    if not st.session_state.messages:
        st.info("Start with a question like “How long do I have to return an item?”")
    for message in st.session_state.messages:
        render_message(message)
    prompt = st.chat_input("Message Acme Support…", key="chat_composer")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        try:
            with st.spinner("Searching Acme’s support knowledge…"):
                response = api.post("/api/chat", {"message": prompt, "conversation_id": st.session_state.conversation_id})
            st.session_state.conversation_id = response["conversation_id"]
            st.session_state.messages.append({"role": "assistant", "content": response["reply"],
                "sources": response.get("sources", []), "confidence": response.get("confidence"),
                "references": response.get("references", []), "ticket": response.get("ticket")})
        except APIError as exc:
            st.session_state.messages.append({"role": "assistant", "content": "I’m sorry, I couldn’t complete that request.", "friendly_error": str(exc)})
        st.rerun()
    st.caption("AI answers use Acme support documents. Don’t share passwords or full card numbers.")
