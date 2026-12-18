"""Single-page Streamlit shell. Feature screens live in frontend/views."""
from html import escape
import os
import streamlit as st

from api_client import SupportAPI
from ui.theme import apply_theme
from views.account import render_account
from views.auth import render_auth
from views.chat import render_chat
from views.conversations import render_conversations
from views.dashboard import render_dashboard
from views.tickets import render_tickets

st.set_page_config(page_title="Acme Smart Support", page_icon="✳", layout="wide", initial_sidebar_state="expanded")
apply_theme()

for key, default in {"token": None, "user": None, "conversation_id": None, "messages": [], "view": "Chat"}.items():
    if key not in st.session_state:
        st.session_state[key] = default

if not st.session_state.user:
    st.sidebar.markdown('<div class="brand"><div class="brand-mark">A</div><div><div class="brand-title">Acme Support</div><div class="brand-sub">AI-powered customer care</div></div></div>', unsafe_allow_html=True)
    with st.sidebar.expander("Connection settings"):
        api_url = st.text_input("API address", os.getenv("API_URL", "http://localhost:8000"), key="api_url").rstrip("/")
    api = SupportAPI(api_url, st.session_state.get("token"))
    render_auth(api)
    st.stop()

user = st.session_state.user
is_admin = user.get("role") == "admin"
workspace_pages = ["Chat", "Conversations", "Tickets", "Account"]
api_url = os.getenv("API_URL", "http://localhost:8000")
api = SupportAPI(api_url, st.session_state.get("token"))
if not is_admin and st.session_state.view not in workspace_pages:
    st.session_state.view = "Chat"
if "workspace_nav" not in st.session_state:
    st.session_state.workspace_nav = "Chat"
if st.session_state.view != "Dashboard" and st.session_state.view in workspace_pages:
    st.session_state.workspace_nav = st.session_state.view
elif is_admin and st.session_state.view == "Dashboard":
    st.session_state.workspace_nav = None


def select_workspace_page():
    st.session_state.view = st.session_state.workspace_nav


def user_initials(full_name: str) -> str:
    parts = full_name.strip().split()
    if not parts:
        return "A"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


with st.sidebar:
    st.markdown('<div class="brand"><div class="brand-mark">A</div><div><div class="brand-title">Acme Support</div><div class="brand-sub">AI-powered customer care</div></div></div>', unsafe_allow_html=True)
    with st.expander("Connection settings"):
        api_url = st.text_input("API address", os.getenv("API_URL", "http://localhost:8000"), key="api_url").rstrip("/")
    api = SupportAPI(api_url, st.session_state.get("token"))

    if is_admin:
        st.markdown('<div class="sidebar-section">ADMINISTRATION</div>', unsafe_allow_html=True)
        if st.button("▦　Dashboard", key="nav-dashboard", type="primary" if st.session_state.view == "Dashboard" else "secondary", use_container_width=True):
            st.session_state.view = "Dashboard"
            st.rerun()
    section_title = "WORKSPACE" if is_admin else "CUSTOMER WORKSPACE"
    st.markdown(f'<div class="sidebar-section">{section_title}</div>', unsafe_allow_html=True)
    if st.session_state.workspace_nav not in workspace_pages and st.session_state.view != "Dashboard":
        st.session_state.workspace_nav = "Chat"
    st.radio("Navigation", workspace_pages, key="workspace_nav", index=None if is_admin and st.session_state.view == "Dashboard" else 0, label_visibility="collapsed",
             format_func=lambda value: {"Chat": "✳　Chat", "Conversations": "◷　Conversations",
                                       "Tickets": "▤　Tickets", "Account": "◉　Account"}[value],
             on_change=select_workspace_page)

    if st.session_state.view == "Chat" and st.button("＋　New conversation", key="new-conversation", use_container_width=True):
        st.session_state.conversation_id = None
        st.session_state.messages = []
        st.rerun()

    st.markdown("---")
    name = escape(str(user.get("full_name", "Acme user")))
    email = escape(str(user.get("email", "")))
    initials = escape(user_initials(str(user.get("full_name", "Acme user"))))
    st.markdown(f'<div class="profile-card"><div class="profile-avatar">{initials}</div><div><div class="profile-name">{name}</div><div class="profile-email">{email}</div></div></div>', unsafe_allow_html=True)
    if st.button("Sign out", key="sign-out", use_container_width=True):
        for key in ("token", "user", "conversation_id", "messages"):
            st.session_state.pop(key, None)
        st.session_state.view = "Chat"
        st.rerun()

view = st.session_state.view
if view == "Dashboard" and is_admin:
    render_dashboard(api)
elif view == "Chat":
    render_chat(api)
elif view == "Conversations":
    render_conversations(api)
elif view == "Tickets":
    render_tickets(api, is_admin)
elif view == "Account":
    render_account()
else:
    render_chat(api)
