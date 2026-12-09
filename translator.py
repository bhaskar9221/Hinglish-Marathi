"""
Translation core: Hinglish -> Marathi (written in English letters). No UI code in here.

Built so that no single model or provider is a point of failure:

  1. Every API provider speaks the OpenAI-compatible chat format, so adding a new one
     is just environment variables (see CUSTOM_* below), never a code change.
  2. Providers are tried in order; the first one that returns a valid answer wins.
  3. Model names live in environment variables, not in code. When a model is retired
     you change a Space variable and restart.
  4. Optional last resort: a small model that runs inside the Space itself
     (LOCAL_MODEL_ID). Host the weights in your own HF repo and it can never be
     withdrawn by anyone else.

Space secrets (set at least one):
  GEMINI_API_KEY, GROQ_API_KEY, OPENROUTER_API_KEY, CUSTOM_API_KEY (+ CUSTOM_BASE_URL, CUSTOM_MODEL)
Optional variables:
  GEMINI_MODEL, GROQ_MODEL, OPENROUTER_MODEL, PROVIDER_ORDER, LOCAL_MODEL_ID
"""

import os
import re
from collections import OrderedDict, namedtuple

from openai import OpenAI

# --------------------------------------------------------------------------- #
# Settings
# --------------------------------------------------------------------------- #
MAX_INPUT_CHARS = 600
MAX_NEW_TOKENS = 400
TEMPERATURE = 0.2  # low = consistent spellings
REQUEST_TIMEOUT = 25  # seconds per provider before moving on
CACHE_SIZE = 500  # repeated sentences cost no API quota

# Every provider here is OpenAI-compatible. Model IDs are defaults only:
# override them with the *_MODEL variables when they get retired.
PROVIDERS = {
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "key_env": "GEMINI_API_KEY",
        "model_env": "GEMINI_MODEL",
        "default_model": "gemini-flash-lite-latest",  # a "latest" alias, so it follows upgrades
    },
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "key_env": "GROQ_API_KEY",
        "model_env": "GROQ_MODEL",
        "default_model": "llama-3.3-70b-versatile",
    },
    "openrouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "key_env": "OPENROUTER_API_KEY",
        "model_env": "OPENROUTER_MODEL",
        "default_model": "openrouter/free",  # router that picks a random free model each request
        # The router can land on a weak or reasoning-heavy model, so give it a second roll
        # and enough tokens that hidden reasoning doesn't eat the whole answer.
        "attempts": 2,
        "max_tokens": 1500,
    },
    # Any other OpenAI-compatible service, configured purely through variables.
    "custom": {
        "base_url": "",  # read from CUSTOM_BASE_URL at call time
        "key_env": "CUSTOM_API_KEY",
        "model_env": "CUSTOM_MODEL",
        "default_model": "",
    },
}

def active_providers():
    """Resolved on every call, so keys added after startup are picked up without a restart."""
    order = [
        p.strip()
        for p in os.getenv("PROVIDER_ORDER", "gemini,groq,openrouter,custom").split(",")
        if p.strip()
    ]
    active = []
    for name in order:
        cfg = PROVIDERS.get(name)
        if not cfg:
            continue
        key = (os.getenv(cfg["key_env"]) or "").strip()
        model = (os.getenv(cfg["model_env"]) or "").strip() or cfg["default_model"]
        base_url = cfg["base_url"]
        if name == "custom":
            base_url = (os.getenv("CUSTOM_BASE_URL") or "").strip()
        if key and base_url and model:
            active.append((name, base_url, key, model,
                           cfg.get("attempts", 1), cfg.get("max_tokens", MAX_NEW_TOKENS)))
    return active


# --------------------------------------------------------------------------- #
# Prompt
#
# Why two lines (Devanagari first, then Roman)? Models write real Marathi far better in
# Devanagari than directly in English letters, where weaker ones just keep the Hindi words
# and bolt Marathi endings on. Writing the Devanagari first forces proper Marathi
# vocabulary and grammar; the Roman line is then a simple transliteration of it.
# --------------------------------------------------------------------------- #
SYSTEM_PROMPT = """You are an expert Hindi-to-Marathi translator. The user sends Hinglish (Hindi mixed with English, typed in Roman letters). You return the same meaning as natural, spoken Marathi.

Reply in EXACTLY this format and nothing else:
MARATHI: <the sentence in proper Marathi, Devanagari script>
ROMAN: <that same Marathi sentence written in simple English letters>

Rules:
1. Real Marathi, not Hindi with Marathi endings. Use Marathi vocabulary AND grammar. Never leave Hindi function words in the output (kya, hai, hain, mujhe, tera, mera, itna, jaldi, bhi, abhi, bahut, kaise, kahan, kuch, aur ...).
2. Verb endings follow Marathi: karta hai -> kartos (to a male friend), kar raha hoon -> karat ahe, aaoge -> yeshil, gaya -> gela, hua -> jhala.
3. When the listener's gender is unknown, address a friend with masculine forms (tu kartos, tu jatos).
4. Useful Hindi -> Marathi words: kya->kay, hai/hain->ahe/ahet, haan->ho, mujhe->mala, tujhe/tumhe->tula/tumhala, mera/meri/mere->majha/majhi/majhe, tera->tujha, hum->amhi, kahan->kuthe, kab->kevha, kyun->ka/kashala, kaise->kase, kaun->kon, kitna->kiti, abhi->ata, bahut->khup, jaldi->lavkar/ghai, itna->evdha, bhi->pan/hi, lekin->pan, aur->ani, kuch->kahi, sab->sagle, chahiye->pahije/hava, pata->mahit, bolo->sang/bola, aao->ya, jao->ja, dekho->pah, ruko->thamb, khana->jevan, accha->chhan/changla, thoda->jara/thoda.
5. ROMAN uses plain English letters only, in the casual way Marathi speakers type in chats: ahe, nahi, kay, mala, tula, khup, kuthe. No diacritics.
6. Keep English words Marathi speakers commonly use as they are (office, meeting, phone, laptop, time, please, ok). Keep names, numbers, emojis and punctuation. Keep the tone (casual stays casual).
7. Ignore request words like "translate", "translate it", "please translate", "in Marathi". They are instructions, not part of the sentence.
8. If the input is already Marathi, just clean it up in the same two-line format."""

FEW_SHOT = [
    ("tera naam kya hai",
     "तुझे नाव काय आहे?", "tujhe nav kay ahe?"),
    ("itni bhi jaldi kya hai",
     "एवढी घाई कशाला आहे?", "evdhi ghai kashala ahe?"),
    ("tu kya kaam karta hai",
     "तू काय काम करतोस?", "tu kay kaam kartos?"),
    ("mujhe bahut bhookh lagi hai",
     "मला खूप भूक लागली आहे", "mala khup bhuk lagli ahe"),
    ("kal meeting hai, please time pe aana",
     "उद्या मीटिंग आहे, please वेळेवर या", "udya meeting ahe, please velevar ya"),
    ("tum kahan ja rahe ho?",
     "तू कुठे चालला आहेस?", "tu kuthe chalala ahes?"),
    ("yeh kitne ka hai",
     "याची किंमत किती आहे?", "yachi kimmat kiti ahe?"),
    ("mujhe samajh nahi aaya, dobara bolo",
     "मला समजलं नाही, पुन्हा सांग", "mala samajla nahi, punha sang"),
    ("aap log khana kha chuke ho kya?",
     "तुम्ही जेवलात का?", "tumhi jevlat ka?"),
    ("mera laptop kharab ho gaya hai",
     "माझा laptop खराब झाला आहे", "majha laptop kharab jhala ahe"),
    ("tum kab aaoge?",
     "तू केव्हा येशील?", "tu kevha yeshil?"),
    ("mujhe nahi pata",
     "मला माहीत नाही", "mala mahit nahi"),
    ("yeh mujhe bahut pasand hai",
     "हे मला खूप आवडतं", "he mala khup avadta"),
]


def build_messages(text: str) -> list[dict]:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for hinglish, marathi, roman in FEW_SHOT:
        messages.append({"role": "user", "content": hinglish})
        messages.append({"role": "assistant", "content": f"MARATHI: {marathi}\nROMAN: {roman}"})
    messages.append({"role": "user", "content": text})
    return messages


# --------------------------------------------------------------------------- #
# Input and output handling
# --------------------------------------------------------------------------- #
# "please translate ..." / "... translate it ?" are commands to us, not part of the sentence.
_OPT = r"\b(?:\s+(?:it|this|that)\b)?(?:\s+(?:in|into|to)\s+marathi\b)?"
_LEAD_META = re.compile(r"^\s*(?:(?:please|pls|plz|kindly|can you)\s+)*translate" + _OPT + r"[\s:,\-]*", re.I)
_TRAIL_META = re.compile(r"[\s,\-:]*(?:(?:please|pls|plz)\s+)?translate" + _OPT + r"\s*[?!.]*\s*$", re.I)


def strip_meta(text: str) -> str:
    text = _LEAD_META.sub("", text)
    text = _TRAIL_META.sub("", text)
    return text.strip()


THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_ROMAN_LINE = re.compile(r"ROMAN\s*[:\uff1a]\s*(.+)", re.IGNORECASE)
_DEVA_LINE = re.compile(r"(?:MARATHI|DEVANAGARI)\s*[:\uff1a]\s*(.+)", re.IGNORECASE)

# Hindi words that should NOT survive into Roman Marathi. A hit means the model fell back
# to Hindi-with-Marathi-endings. (Words valid in both languages, like "nahi", are left out.)
HINDI_MARKERS = {
    "kya", "hai", "hain", "mujhe", "tumhe", "tera", "teri", "mera", "meri", "mere", "hum",
    "kyun", "kyu", "kaise", "kahan", "bahut", "itna", "itni", "itne", "abhi", "jaldi",
    "bhi", "aur", "lekin", "kuch", "hoga", "hogi", "chahiye", "raha", "rahi",
}
_WORD = re.compile(r"[a-z']+")

Translation = namedtuple("Translation", "roman devanagari source")


def _tidy(text: str) -> str:
    return (text or "").strip().strip("*_`\"'\u201c\u201d").strip()


def clean(text: str) -> str:
    """Strip reasoning blocks some models add."""
    text = THINK_RE.sub("", text or "")
    if "<think>" in text.lower():
        text = re.split(r"<think>", text, flags=re.IGNORECASE)[0]
    return text.strip()


def parse_output(raw: str):
    """Returns (roman, devanagari) or None if the reply is unusable."""
    text = clean(raw)
    roman_m, deva_m = _ROMAN_LINE.search(text), _DEVA_LINE.search(text)
    deva = _tidy(deva_m.group(1)) if deva_m else ""
    if roman_m:
        roman = _tidy(roman_m.group(1))
    elif not DEVANAGARI_RE.search(text) and "\n" not in text.strip():
        roman = _tidy(text)  # model ignored the format but answered in Roman letters
    else:
        return None
    if not roman or DEVANAGARI_RE.search(roman):
        return None
    return roman, deva


def hindi_hits(roman: str) -> list:
    return sorted(set(_WORD.findall(roman.lower())) & HINDI_MARKERS)


# --------------------------------------------------------------------------- #
# Backends
# --------------------------------------------------------------------------- #
def call_provider(base_url: str, api_key: str, model: str, messages: list[dict],
                  max_tokens: int = MAX_NEW_TOKENS) -> str:
    client = OpenAI(
        base_url=base_url, api_key=api_key, timeout=REQUEST_TIMEOUT, max_retries=0
    )
    kwargs = dict(model=model, messages=messages, max_tokens=max_tokens)
    try:
        resp = client.chat.completions.create(temperature=TEMPERATURE, **kwargs)
    except Exception as err:
        # Newer models (e.g. recent Gemini and reasoning models) reject sampling parameters.
        # Retry once without temperature instead of failing over to a weaker provider.
        if "temperature" not in str(err).lower() and "sampling" not in str(err).lower():
            raise
        resp = client.chat.completions.create(**kwargs)
    return resp.choices[0].message.content or ""


_local = {}


def call_local(messages: list[dict]) -> str:
    """Optional model running inside the host (CPU). Enabled by LOCAL_MODEL_ID."""
    model_id = os.getenv("LOCAL_MODEL_ID")
    if not model_id:
        return ""
    if "pipe" not in _local:  # lazy: nothing is downloaded unless an API fails
        from transformers import pipeline

        _local["pipe"] = pipeline("text-generation", model=model_id)
    result = _local["pipe"](messages, max_new_tokens=160, do_sample=False)
    return result[0]["generated_text"][-1]["content"]


CACHE: "OrderedDict[str, Translation]" = OrderedDict()


def translate_text(text: str):
    """Returns a Translation, or None if every backend failed."""
    cache_key = " ".join(text.lower().split())
    if cache_key in CACHE:
        CACHE.move_to_end(cache_key)
        return CACHE[cache_key]

    messages = build_messages(text)
    attempts = []
    for n, b, k, m, tries, mt in active_providers():
        for _ in range(tries):
            attempts.append((f"{n}:{m}", lambda b=b, k=k, m=m, mt=mt: call_provider(b, k, m, messages, mt)))
    attempts.append(("local", lambda: call_local(messages)))

    best = None  # least-Hindi answer seen, used only if nothing comes back clean
    for label, run in attempts:
        try:
            raw = run()
        except Exception as err:  # rate limit, retired model, outage, timeout...
            print(f"[{label}] failed: {err!r}")
            continue
        parsed = parse_output(raw)
        if parsed is None:
            print(f"[{label}] returned unusable output, trying next")
            continue
        roman, deva = parsed
        hits = hindi_hits(roman)
        result = Translation(roman, deva, label)
        if not hits:
            print(f"[{label}] ok")
            CACHE[cache_key] = result
            if len(CACHE) > CACHE_SIZE:
                CACHE.popitem(last=False)
            return result
        print(f"[{label}] still has Hindi words {hits}, trying next")
        if best is None or len(hits) < best[1]:
            best = (result, len(hits))
    return best[0] if best else None


# --------------------------------------------------------------------------- #
# Entry points for the UI
# --------------------------------------------------------------------------- #
EXAMPLES = [
    "tera naam kya hai",
    "mujhe bahut bhookh lagi hai",
    "kal subah 10 baje office aana, late mat hona",
    "yaar tu kab tak free hai? movie dekhne chalte hain",
    "mujhe samajh nahi aaya, ek baar phir se bolo",
]


def respond_full(message) -> dict:
    """Validate, translate, and always return {text, devanagari, ok, source}."""
    def fail(msg):
        return {"text": msg, "devanagari": "", "ok": False, "source": ""}

    text = strip_meta((message or "").strip())

    if not text:
        return fail("Type the Hinglish sentence you want in Marathi, and I'll translate it.")
    if len(text) > MAX_INPUT_CHARS:
        return fail(f"That's a bit long. Please keep it under {MAX_INPUT_CHARS} characters.")
    if not active_providers() and not os.getenv("LOCAL_MODEL_ID"):
        return fail(
            "No translation backend is set up yet. Add at least one API key "
            "(GEMINI_API_KEY, GROQ_API_KEY or OPENROUTER_API_KEY) to the app's secrets "
            "and reboot it."
        )

    result = translate_text(text)
    if result is None:
        return fail("Couldn't reach a translation model just now. Please try again in a moment.")
    return {"text": result.roman, "devanagari": result.devanagari, "ok": True, "source": result.source}


def respond_with_status(message):
    r = respond_full(message)
    return r["text"], r["ok"]


def respond(message) -> str:
    return respond_full(message)["text"]
