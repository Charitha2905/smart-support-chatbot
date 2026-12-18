import streamlit as st
from ui.components import page_header


def render_account():
    user = st.session_state.user
    page_header("YOUR WORKSPACE", "Account", "Your Acme Smart Support account and privacy information.")
    with st.container(border=True):
        st.markdown(f"### {user['full_name']}")
        st.write(user["email"])
        st.caption(f"Account type · {user['role'].title()}")
        st.caption(f"Member since · {user.get('created_at','')[:10]}")
    st.info("Your account owns your conversation history and support tickets. Acme Support will never ask you for your password or full payment card number here.")
    if st.button("Sign out", type="secondary"):
        for key in ("token", "user", "conversation_id", "messages"):
            st.session_state.pop(key, None)
        st.session_state.view = "Chat"
        st.rerun()
