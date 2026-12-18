import streamlit as st
from api_client import APIError, SupportAPI
from ui.components import page_header


def render_auth(api: SupportAPI):
    page_header("ACME · CUSTOMER CARE", "Support that gets it.", "Sign in to chat with Acme Support and keep every request in one place.")
    left, panel, right = st.columns([1, 1.15, 1])
    with panel:
        sign_in, register = st.tabs(["Sign in", "Create account"])
        with sign_in:
            with st.form("login_form"):
                email = st.text_input("Email", placeholder="you@example.com", key="login_email")
                password = st.text_input("Password", type="password", key="login_password")
                submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)
            if submitted:
                try:
                    data = api.post("/api/auth/login", {"email": email, "password": password})
                    st.session_state.token, st.session_state.user = data["access_token"], data["user"]
                    st.session_state.view = "Dashboard" if data["user"]["role"] == "admin" else "Chat"
                    st.rerun()
                except APIError as exc:
                    st.error(str(exc))
        with register:
            with st.form("register_form"):
                full_name = st.text_input("Full name", placeholder="Taylor Customer", key="register_name")
                email = st.text_input("Email", placeholder="you@example.com", key="register_email")
                password = st.text_input("Password", type="password", help="Use at least 10 characters.", key="register_password")
                submitted = st.form_submit_button("Create account", type="primary", use_container_width=True)
            if submitted:
                try:
                    data = api.post("/api/auth/register", {"full_name": full_name, "email": email, "password": password})
                    st.session_state.token, st.session_state.user = data["access_token"], data["user"]
                    st.session_state.view = "Chat"
                    st.rerun()
                except APIError as exc:
                    st.error(str(exc))
        st.caption("Your account keeps your conversations and tickets private.")
