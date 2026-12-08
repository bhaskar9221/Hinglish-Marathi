# Hinglish to Marathi (Streamlit)

Type a sentence in Hinglish and get the Marathi back, written in English letters.

## Deploy free on Streamlit Community Cloud
1. Push this folder to a GitHub repo (`.streamlit/secrets.toml` is gitignored; never commit keys).
2. On share.streamlit.io choose **Create app**, pick the repo, and set the main file to `streamlit_app.py`.
3. Open **Advanced settings > Secrets** and paste the lines from `.streamlit/secrets.toml.example` with at least one key filled in.
4. Deploy. Apps sleep after 12 hours without visitors; the next visit wakes them.

## Run locally
    pip install -r requirements.txt
    cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # then fill in a key
    streamlit run streamlit_app.py

Providers are tried in order (Gemini, Groq, OpenRouter, then any custom OpenAI-compatible one via
`CUSTOM_BASE_URL`, `CUSTOM_API_KEY`, `CUSTOM_MODEL`). Model names are secrets/variables, not code.
