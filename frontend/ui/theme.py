"""Central visual system: dark navy surfaces, restrained indigo accents, and responsive layout."""
import streamlit as st


def apply_theme():
    st.markdown("""<style>
    :root{
      color-scheme:dark;
      --bg:#0a0d18;--panel:#111827;--panel2:#151d2e;--line:#26324a;--muted:#bbc6d7;
      --text:#f3f5fb;--accent:#8b8bff;--accent2:#5ba7ff;--green:#48d6aa;
      --font-body:16px;--font-copy:17px;--font-h1:32px;--font-h2:23px;--font-h3:23px;
      --font-sidebar:17px;--font-label:17px;--font-api-label:15px;--font-control:16px;--font-placeholder:15px;
      --font-button:16px;--font-caption:14px;--font-badge:14px;--font-metric:32px;
      --line-body:1.65;--line-heading:1.3;--line-control:1.5;
    }
    html,body,.stApp{font-family:Inter,ui-sans-serif,system-ui,-apple-system,'Segoe UI',sans-serif;font-size:var(--font-body);line-height:var(--line-body)}
    .stApp{background:radial-gradient(ellipse at 5% -10%,rgba(83,91,193,.2),transparent 36%),radial-gradient(ellipse at 100% 20%,rgba(48,104,172,.11),transparent 28%),var(--bg);color:var(--text)}
    .block-container{max-width:1160px;padding:1.7rem 2rem 7rem}
    section[data-testid="stSidebar"][aria-expanded="true"]{width:290px!important;min-width:280px!important;max-width:300px!important}
    [data-testid="stSidebar"]{background:linear-gradient(180deg,#0e1422,#0b101b);border-right:1px solid #202a3d}
    [data-testid="stSidebar"] .block-container{padding:1.2rem 1rem}
    [data-testid="stSidebarContent"]{width:100%}

    /* Page hierarchy and readable body copy */
    h1,h2,h3{letter-spacing:-.035em!important;color:#f6f7fc!important;overflow-wrap:anywhere}
    h1{font-size:var(--font-h1)!important;line-height:1.25!important;font-weight:750!important}
    h2{font-size:var(--font-h2)!important;line-height:var(--line-heading)!important;font-weight:700!important}
    h3{font-size:var(--font-h3)!important;line-height:1.4!important;font-weight:680!important}
    h4{font-size:20px!important;line-height:1.45!important;font-weight:650!important}
    p,span,label,div{font-family:Inter,ui-sans-serif,system-ui,-apple-system,'Segoe UI',sans-serif}
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li{font-size:var(--font-copy);line-height:1.65}
    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] p,
    .subtle{font-size:var(--font-caption)!important;line-height:1.55!important;color:#bbc6d7}
    label,[data-testid="stWidgetLabel"] p{font-size:var(--font-label)!important;line-height:1.5!important}
    .brand{display:flex;align-items:center;gap:.8rem;padding:.4rem .15rem 1.15rem;border-bottom:1px solid var(--line);margin-bottom:1.05rem}
    .brand-mark{width:48px;height:48px;flex:0 0 48px;border-radius:15px;display:grid;place-items:center;background:linear-gradient(135deg,#8b83ff,#4ca8fb);color:white;font-weight:800;font-size:20px;box-shadow:0 8px 24px #6371dd44}
    .brand-title{font-weight:750;color:#f7f8fc;font-size:20px;line-height:1.3}
    .brand-sub{color:var(--muted);font-size:14px;margin-top:3px;line-height:1.5}
    .sidebar-section{margin:.8rem .65rem .45rem;color:#9eacc3;font-size:14px;line-height:1.45;font-weight:750;letter-spacing:.1em}
    .profile-card{display:flex;align-items:center;gap:.75rem;padding:.85rem .75rem;margin:.6rem 0 .55rem;border:1px solid #29354b;border-radius:15px;background:linear-gradient(145deg,#151d2d,#101725)}
    .profile-avatar{width:42px;height:42px;flex:0 0 42px;border:1px solid #4a5183;border-radius:50%;display:grid;place-items:center;background:#292d50;color:#d5d5ff;font-weight:750;font-size:15px}
    .profile-name{font-size:16px;line-height:1.35;color:#f3f5fb;font-weight:700;overflow-wrap:anywhere}
    .profile-email{font-size:14px;line-height:1.4;color:#bbc6d7;overflow-wrap:anywhere}
    .eyebrow{font-size:12px;text-transform:uppercase;letter-spacing:.16em;color:#a5a9ff;font-weight:750;line-height:1.5}
    .page-hero{border:1px solid #2a3650;border-radius:20px;padding:1.35rem 1.55rem;background:linear-gradient(115deg,rgba(23,32,54,.96),rgba(17,23,39,.94) 65%,rgba(31,27,57,.8));box-shadow:0 12px 36px #0002;margin-bottom:1.15rem}
    .page-hero h1{font-size:var(--font-h1)!important;margin:.35rem 0 .55rem;line-height:1.25!important}
    .page-hero p{font-size:var(--font-copy)!important;color:#bdc8dc;margin:0;line-height:1.65}

    /* Metrics and conversation cards */
    [data-testid="stMetric"]{background:linear-gradient(145deg,#151d2d,#101725);border:1px solid #27334a;border-radius:16px;padding:1rem 1.05rem;box-shadow:0 8px 24px #0002;min-height:106px}
    [data-testid="stMetricLabel"]{color:#bec9db!important;font-size:var(--font-caption)!important;line-height:1.5!important}
    [data-testid="stMetricValue"]{color:#f4f6ff!important;font-size:var(--font-metric)!important;line-height:1.2!important;font-weight:750}
    [data-testid="stChatMessage"]{border:1px solid #29354b;border-radius:17px;padding:.9rem 1rem;margin:.65rem 0;background:rgba(19,27,42,.82)}
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]){background:linear-gradient(145deg,#151c2d,#121a29);border-color:#343c63}
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]){background:linear-gradient(145deg,#1a2340,#151d32);border-color:#344b79}
    [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] li{font-size:17px;line-height:1.7;margin:.3rem 0 .75rem}
    [data-testid="stChatMessage"] [data-testid="stCaptionContainer"] p{font-size:var(--font-caption);line-height:1.55}

    /* Sidebar navigation, controls, forms, and feedback */
    [data-testid="stSidebar"] [data-testid="stRadio"] label{display:flex;align-items:center;min-height:50px;font-size:18px!important;line-height:1.45!important;padding:.25rem .7rem!important;margin:.22rem 0;border:1px solid transparent;border-left:3px solid transparent;border-radius:12px;transition:background .16s ease,border-color .16s ease,color .16s ease}
    [data-testid="stSidebar"] [data-testid="stRadio"] label:hover{background:#151f34;border-color:#29354b;color:#f4f6ff}
    [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked){background:#1a2340;border-color:#34476d;border-left-color:#8b8bff;color:#f7f8ff}
    [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p{font-weight:700;color:#f7f8ff}
    [data-testid="stSidebar"] [data-testid="stRadio"] label p{font-size:18px;line-height:1.4}
    [data-testid="stSidebar"] [data-testid="stRadio"] label p::first-letter{font-size:21px}
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p{font-size:15px!important}
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{font-size:14px!important}
    [data-testid="stSidebar"] .st-key-nav-dashboard button{min-height:50px;text-align:left;padding:.55rem .8rem;font-size:18px!important;font-weight:700!important;transition:background .16s ease,border-color .16s ease,color .16s ease}
    [data-testid="stSidebar"] .st-key-nav-dashboard button[kind="primary"]{background:#1a2340;border-color:#485b87;border-left:3px solid #8b8bff;color:#f7f8ff}
    [data-testid="stSidebar"] .st-key-nav-dashboard button[kind="secondary"]{background:transparent;border-color:transparent;color:#d0d8e8}
    [data-testid="stSidebar"] .st-key-new-conversation button{min-height:48px;border-color:#4a5084;color:#d7d8ff;background:#191d35}
    [data-testid="stSidebar"] .st-key-sign-out button{min-height:44px;color:#d9e0ee;background:#121a29}
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p{font-size:var(--font-api-label)!important;line-height:1.45!important}
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{font-size:var(--font-caption)!important;line-height:1.55!important;color:#bbc6d7}
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] strong{font-size:16px;font-weight:700;line-height:1.5}
    [data-testid="stChatInput"]{border:1px solid #34415b;border-radius:18px;background:#111827;box-shadow:0 14px 36px #0005;padding:.25rem}
    [data-testid="stChatInput"] textarea{font-size:var(--font-control)!important;line-height:var(--line-control)!important;padding:.8rem .9rem!important;min-height:50px!important}
    [data-testid="stChatInput"] button{border-radius:12px!important;background:linear-gradient(135deg,#7779ed,#4b9de8)!important;color:white!important;border:0!important}
    .stButton button,.stFormSubmitButton button{font-size:var(--font-button)!important;font-weight:600!important;line-height:1.45!important;border-radius:11px;min-height:2.7rem;padding:.55rem .85rem;border:1px solid #34415b;white-space:normal;overflow-wrap:anywhere;transition:all .16s ease}
    .stButton button:hover,.stFormSubmitButton button:hover{border-color:#8588fa;color:#fff;transform:translateY(-1px)}
    input,textarea,[data-baseweb="select"]>div{font-size:var(--font-control)!important;line-height:var(--line-control)!important;border-radius:10px!important;max-width:100%}
    input::placeholder,textarea::placeholder{font-size:var(--font-placeholder)!important;line-height:1.5!important;color:#b6c3d8!important;opacity:1!important}
    [data-testid="stChatInput"] textarea::placeholder{font-size:16px!important;color:#b6c3d8!important;opacity:1!important}
    [data-baseweb="select"] *{font-size:var(--font-control)!important;line-height:var(--line-control)!important}
    [data-testid="stTabs"] button{font-size:var(--font-label)!important;line-height:1.5!important}
    [data-testid="stExpander"]{border:1px solid #29354b;border-radius:13px;background:#11182766}
    [data-testid="stExpander"] summary{font-size:var(--font-label);line-height:1.5}
    [data-testid="stAlert"]{font-size:var(--font-copy);line-height:1.6}
    [data-testid="stAlert"] [data-testid="stMarkdownContainer"] p{font-size:var(--font-copy);line-height:1.6}
    [data-testid="stDataFrame"]{border:1px solid #29354b;border-radius:14px;overflow:hidden}

    /* Source and ticket badges */
    .source-badge{display:inline-block;border:1px solid #4c508d;background:#292d50;color:#c5c6ff;border-radius:999px;padding:.27rem .7rem;margin:.12rem .32rem .25rem 0;font-size:var(--font-badge);line-height:1.45;font-weight:650}
    .ticket-chip{display:inline-block;border-radius:999px;padding:.25rem .7rem;font-size:var(--font-badge);line-height:1.45;font-weight:700;border:1px solid #35415b;background:#192235;color:#c8d3e6}
    .status-open{color:#ffd28c;border-color:#765b36;background:#392d1c}.status-in_progress{color:#91c8ff;border-color:#355c83;background:#192f45}.status-resolved,.status-closed{color:#80e3c2;border-color:#34715f;background:#18382f}
    .priority-urgent{color:#ff9da8;border-color:#88404e;background:#411e2b}.priority-high{color:#ffc28e;border-color:#825c39;background:#392a1d}.priority-normal{color:#c5c6ff;border-color:#4c508d;background:#292d50}.priority-low{color:#9eacc0}
    .section-head{margin:1.5rem 0 .7rem}

    /* Preserve comfortable type sizes on narrow screens without clipping controls. */
    @media(max-width:760px){
      :root{--font-h2:23px;--font-h3:23px;--font-metric:30px}
      .block-container{padding:.95rem .8rem 6.5rem}
      .page-hero{padding:1.05rem 1rem;border-radius:16px}
      .page-hero h1{font-size:var(--font-h1)!important;line-height:1.28!important}
      [data-testid="stMetric"]{padding:.75rem;min-height:94px}
      [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] p,
      [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] li{font-size:17px;line-height:1.7}
      .stButton button,.stFormSubmitButton button{min-height:2.75rem}
      section[data-testid="stSidebar"][aria-expanded="true"]{width:min(300px,90vw)!important;min-width:min(280px,90vw)!important;max-width:90vw!important}
      .brand{padding-bottom:.9rem}
      .brand-title{font-size:19px}
      [data-testid="stSidebar"] [data-testid="stRadio"] label{min-height:48px;font-size:17px!important}
      [data-testid="stSidebar"] [data-testid="stRadio"] label p{font-size:17px}
      .profile-card{padding:.75rem .65rem}
    }
    </style>""", unsafe_allow_html=True)
