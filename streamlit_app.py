import os
import random
import textwrap

import streamlit as st

import translator as T

APP_NAME = "Kay Mhanu?"  # "What should I say?" in Marathi. Change the name here.

GREETINGS = [
    ("Namaskar!", "Hello!"),
    ("Kasa kay?", "What's up?"),
    ("Kasa ahes?", "How are you?"),
    ("Chala, bolu!", "Come on, let's talk!"),
]
CHEERS = [
    ("Zakkas!", "Awesome!"),
    ("Chhan!", "Lovely!"),
    ("Bhari!", "Brilliant!"),
    ("Mast!", "Super!"),
    ("Waah!", "Wow!"),
]
CELEBRATE_EMOJI = ["🎉", "🥳", "🎊", "✨", "🔥"]

st.set_page_config(page_title=APP_NAME, page_icon="🦜")

STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Baloo+2:wght@500;700;800&display=swap');

/* Scoped on purpose: a blanket font override would also hit Streamlit's icon font. */
.stApp, .stMarkdown, .stButton button, .stTextInput input,
[data-testid="stChatInput"] textarea, [data-testid="stChatMessage"],
[data-testid="stSidebar"] h3, [data-testid="stSidebar"] p {
  font-family: 'Baloo 2', system-ui, sans-serif;
}
.stApp {
  background: radial-gradient(circle at 12% 8%, #FFE066 0, transparent 38%),
              radial-gradient(circle at 92% 18%, #FFB3C7 0, transparent 34%),
              linear-gradient(180deg, #FFF8E1 0%, #FFEFF4 100%);
  background-color: #FFF3D6; /* after the shorthand, or the shorthand would reset it */
}
header[data-testid="stHeader"] { background: transparent; }

.hero {
  text-align: center;
  padding: 1.1rem 1rem 1.3rem;
  margin: 0 0 1rem;
  border-radius: 28px;
  background: #ffffffcc;
  border: 3px solid #2D1B4E;
  box-shadow: 6px 6px 0 #FF5D73;
}
.hero-greet { font-size: 2.3rem; font-weight: 800; color: #D6204A; line-height: 1.1; }
.hero-mean  { font-size: 0.95rem; color: #7a6a99; margin-top: 0.1rem; }
.hero-title { font-size: 1.5rem; font-weight: 700; color: #2D1B4E; margin-top: 0.7rem; }
.hero-sub   { font-size: 1.05rem; color: #2D1B4E; }
.wave { display: inline-block; animation: wave 2.2s ease-in-out infinite; transform-origin: 70% 70%; }
@keyframes wave {
  0%, 60%, 100% { transform: rotate(0deg); }
  10%, 30% { transform: rotate(16deg); }
  20%, 40% { transform: rotate(-10deg); }
  50% { transform: rotate(8deg); }
}
@media (prefers-reduced-motion: reduce) { .wave { animation: none; } }

[data-testid="stChatMessage"] {
  border-radius: 22px;
  border: 2px solid #2D1B4E;
  padding: 0.7rem 1rem;
  margin-bottom: 0.7rem;
  background: #ffffff;
  box-shadow: 3px 3px 0 #2D1B4E22;
}
[data-testid="stChatMessage"]:has([aria-label="Chat message from user"]) {
  background: #FFD6DE;
}
[data-testid="stCode"] pre, [data-testid="stCode"] code {
  font-family: 'Baloo 2', system-ui, sans-serif !important;
  font-size: 1.25rem !important;
  font-weight: 600;
  color: #0f766e;
  white-space: pre-wrap !important;
}
[data-testid="stCode"] { border-radius: 16px; border: 2px dashed #14B8A6; background: #F0FDFA; }
[data-testid="stCode"] pre { background: transparent !important; }

[data-testid="stChatInput"] { border-radius: 24px; }
section[data-testid="stSidebar"] { border-right: 3px solid #2D1B4E; }
.stButton > button {
  border-radius: 999px; border: 2px solid #2D1B4E; font-weight: 600;
}
.stButton > button:hover { background: #FFE066; color: #2D1B4E; }

/* ---- Readability: pin every colour so the app looks the same in a light or dark browser.
        (Without this, Streamlit's dark theme puts light text on the pastel background.) ---- */
html, body, .stApp { color-scheme: light; }
.stApp, .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
[data-testid="stMarkdownContainer"] p { color: #2D1B4E !important; }
.stApp h1 *, .stApp h2 *, .stApp h3 *, .stApp h4 * { color: #2D1B4E !important; }
header[data-testid="stHeader"], header[data-testid="stHeader"] * {
  color: #2D1B4E !important; background-color: transparent !important;
}
[data-testid="stIconMaterial"], section[data-testid="stSidebar"] button, section[data-testid="stSidebar"] button * {
  color: #2D1B4E !important;
}
section[data-testid="stSidebar"] .stButton > button, section[data-testid="stSidebar"] .stButton > button * { color: #2D1B4E !important; }

.stButton > button { background: #FFFDF5 !important; color: #2D1B4E !important; }
.stButton > button p { color: #2D1B4E !important; }
.stButton > button:hover { background: #FFE066 !important; }

section[data-testid="stSidebar"], section[data-testid="stSidebar"] > div { background: #FFE9F0 !important; }

[data-testid="stChatMessage"] > div:first-child { background: #ffffff !important; }
[data-testid="stChatMessage"] p { color: #2D1B4E !important; }

[data-testid="stBottom"], [data-testid="stBottom"] > div { background: transparent !important; }
[data-testid="stChatInput"] { background: #ffffff !important; border: 2px solid #2D1B4E !important; border-radius: 24px; }
[data-testid="stChatInput"] > div { background: transparent !important; }
[data-testid="stChatInput"] textarea {
  background: transparent !important; color: #2D1B4E !important; -webkit-text-fill-color: #2D1B4E;
}
[data-testid="stChatInput"] textarea::placeholder { color: #6b5b8a !important; opacity: 1; }
[data-testid="stChatInput"] button { background: #FF5D73 !important; color: #ffffff !important; }

[data-testid="stToast"] {
  background: #ffffff !important; border: 2px solid #2D1B4E; border-radius: 16px;
}
[data-testid="stToast"] * { color: #2D1B4E !important; }
</style>
"""
st.markdown(STYLE, unsafe_allow_html=True)


def load_secrets():
    """Copy Streamlit secrets into environment variables (the translator reads those).

    Handles keys pasted at the top level or under a [section] header.
    Returns (names_seen, problem). Only names are ever reported, never values.
    """
    seen, problem = [], None
    try:
        for key, value in st.secrets.items():
            pairs = value.items() if hasattr(value, "items") else [(key, value)]
            for name, val in pairs:
                if isinstance(val, str):
                    seen.append(name)
                    if val.strip():
                        os.environ[name] = val.strip()
    except FileNotFoundError:  # no secrets configured at all
        pass
    except Exception as err:  # e.g. malformed TOML
        problem = type(err).__name__
    return seen, problem


secret_names, secrets_problem = load_secrets()

# --- session state ---------------------------------------------------------
if "history" not in st.session_state:
    st.session_state.history = []  # list of (role, text, devanagari, source)
if "greeting" not in st.session_state:
    st.session_state.greeting = random.choice(GREETINGS)
if "wins" not in st.session_state:
    st.session_state.wins = 0  # successful translations this session

# --- hero ------------------------------------------------------------------
greet, greet_meaning = st.session_state.greeting
st.markdown(
    textwrap.dedent(f"""\
<div class="hero">
<div class="hero-greet"><span class="wave">👋</span> {greet}</div>
<div class="hero-mean">({greet_meaning})</div>
<div class="hero-title">{APP_NAME} 🦜</div>
<div class="hero-sub">Type it in Hinglish. I'll say it in Marathi!</div>
</div>"""),
    unsafe_allow_html=True,
)

# --- sidebar ---------------------------------------------------------------
if not T.active_providers():
    with st.sidebar:
        st.warning("No API key found.")
        if secrets_problem:
            st.write(f"Your secrets could not be read ({secrets_problem}). Check the TOML format: "
                     '`GEMINI_API_KEY = "your-key"` with quotes.')
        elif secret_names:
            st.write("Secret names I can see: " + ", ".join(f"`{n}`" for n in secret_names)
                     + ". Expected one of `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY` "
                       "with a non-empty value.")
        else:
            st.write("I can't see any secrets. Add them in the app's Settings > Secrets, then reboot.")

clicked = None


def example_buttons(where, prefix):
    """Tappable example sentences. Returns the one clicked, if any."""
    picked = None
    with where:
        st.subheader("Not sure what to type? 👇")
        for i, example in enumerate(T.EXAMPLES):
            if st.button(example, key=f"{prefix}{i}", use_container_width=True):
                picked = example
    return picked


# The sidebar is hidden behind a menu on phones, so also show examples on the main page
# until the first message.
if not st.session_state.history:
    clicked = example_buttons(st.container(), "main")
clicked = example_buttons(st.sidebar, "side") or clicked


# --- chat ------------------------------------------------------------------
DEBUG = st.query_params.get("debug") == "1"  # add ?debug=1 to the URL to see which model answered

with st.sidebar:
    show_deva = st.toggle("Also show Marathi script (मराठी)", value=False)


def show(role: str, text: str, deva: str = "", source: str = ""):
    with st.chat_message(role, avatar="😄" if role == "user" else "🦜"):
        if role == "assistant":
            st.code(text, language="text")  # code blocks come with a copy button
            if show_deva and deva:
                st.markdown(f"**{deva}**")
            if DEBUG and source:
                st.caption(f"via {source}")
        else:
            st.write(text)


def celebrate():
    st.session_state.wins += 1
    cheer, meaning = random.choice(CHEERS)
    st.toast(f"{cheer} ({meaning})", icon=random.choice(CELEBRATE_EMOJI))
    if st.session_state.wins == 1 or st.session_state.wins % 5 == 0:
        st.balloons()  # a bigger party for the first one and every 5th


for role, text, deva, source in st.session_state.history:
    show(role, text, deva, source)

prompt = st.chat_input("Type Hinglish here...") or clicked
if prompt:
    show("user", prompt)
    with st.spinner("Thinking in Marathi... 🤔"):
        result = T.respond_full(prompt)
    show("assistant", result["text"], result["devanagari"], result["source"])
    st.session_state.history += [
        ("user", prompt, "", ""),
        ("assistant", result["text"], result["devanagari"], result["source"]),
    ]
    if result["ok"]:
        celebrate()
