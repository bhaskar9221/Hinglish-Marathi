import os

import streamlit as st

st.set_page_config(page_title="Hinglish to Marathi", page_icon="💬")

# Streamlit Cloud keeps secrets in st.secrets; the translator reads environment variables.
# This must run before `translator` is imported, because it reads the keys at import time.
try:
    for _key, _value in st.secrets.items():
        if isinstance(_value, str):
            os.environ.setdefault(_key, _value)
except Exception:  # no secrets file when running locally without one
    pass

import translator as T  # noqa: E402

st.title("Hinglish to Marathi")
st.caption("Type a sentence in Hinglish. You get the Marathi back, written in English letters.")

if "history" not in st.session_state:
    st.session_state.history = []  # list of (role, text)

clicked = None
with st.sidebar:
    st.subheader("Try an example")
    for example in T.EXAMPLES:
        if st.button(example, use_container_width=True):
            clicked = example


def show(role: str, text: str):
    with st.chat_message(role):
        if role == "assistant":
            st.code(text, language="text")  # code blocks come with a copy button
        else:
            st.write(text)


for role, text in st.session_state.history:
    show(role, text)

prompt = st.chat_input("Type Hinglish here, e.g. aaj dinner mein kya hai?") or clicked
if prompt:
    show("user", prompt)
    with st.spinner("Translating..."):
        answer = T.respond(prompt)
    show("assistant", answer)
    st.session_state.history += [("user", prompt), ("assistant", answer)]
