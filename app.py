import base64
import html
import io
import json
import random
import re
import time
from datetime import date, datetime, timedelta, timezone

import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types
from pypdf import PdfReader, PdfWriter

MODEL = "gemini-3.5-flash-lite"
IST = timezone(timedelta(hours=5, minutes=30))
NOT_FOUND = "I couldn't find this in your notes."
STOP = set("a an the is are was of to in on for and or what how why does do explain me with this that it".split())
QUOTES = [
    "Future you is taking notes. Make them proud.",
    "Your brain is buffering, not broken. Keep going.",
    "Main character energy: open the book.",
    "Low-key studying now, high-key winning later.",
    "One topic at a time. That's the whole glow-up.",
    "Doubts are just side quests. Clear them.",
]
PAGES = ["Home", "AI Tutor", "Quiz Arena", "Study Tools", "My Progress"]
NAV_ICONS = {"Home": "home", "AI Tutor": "forum", "Quiz Arena": "quiz",
             "Study Tools": "timer", "My Progress": "trending_up"}


# ---------- Helpers ----------
def today():
    return datetime.now(IST).date().isoformat()


def words(text):
    return set(re.findall(r"\w+", text.lower())) - STOP


MAX_NOTES = 500000  # characters sent to the AI


@st.cache_data(show_spinner="Reading scanned pages...", max_entries=3)
def scan_pdf(data):
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
    pages = PdfReader(io.BytesIO(data)).pages
    text = []
    for start in range(0, len(pages), 10):
        part = PdfWriter()
        for page in pages[start:start + 10]:
            part.add_page(page)
        buffer = io.BytesIO()
        part.write(buffer)
        reply = client.models.generate_content(model=MODEL, contents=[
            types.Part.from_bytes(data=buffer.getvalue(), mime_type="application/pdf"),
            "Write out all the text in these pages, including handwriting. Output only that text."])
        text.append(reply.text or "")
    return " ".join(text)


def read_notes(file):
    file.seek(0)
    if not file.name.lower().endswith(".pdf"):
        return file.read().decode("utf-8", errors="ignore")
    data = file.read()
    pages = PdfReader(io.BytesIO(data)).pages
    text = " ".join(page.extract_text() or "" for page in pages)
    if len(text.strip()) >= 50 * len(pages):
        return text
    try:
        return scan_pdf(data)
    except Exception as e:
        st.error(f"Couldn't read the scanned pages: {type(e).__name__}: {e}"[:400])
        return text


def find_relevant(notes, question):
    tokens = notes.split()
    chunks = [" ".join(tokens[i:i + 200]) for i in range(0, len(tokens), 150)]
    q = words(question)
    ranked = sorted(chunks, key=lambda c: len(q & words(c)), reverse=True)
    return [c for c in ranked[:3] if q & words(c)]


def ask_ai(prompt, as_json=False):
    try:
        client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
        config = {"response_mime_type": "application/json"} if as_json else None
        text = client.models.generate_content(model=MODEL, contents=prompt, config=config).text
        return json.loads(text) if as_json else text
    except Exception as e:
        st.error("The AI couldn't answer. Reason:")
        st.code(f"{type(e).__name__}: {e}"[:600], language=None)
        return None


def log(activity):
    st.session_state.activity.append({"date": today(), "text": activity})


def streak():
    days = {a["date"] for a in st.session_state.activity}
    day = datetime.now(IST).date()
    if day.isoformat() not in days:
        day -= timedelta(days=1)
    count = 0
    while day.isoformat() in days:
        count += 1
        day -= timedelta(days=1)
    return count


def goto(page):
    st.session_state.page = page


def svg(body, box="0 0 40 40", width=44, css=""):
    code = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}">{body}</svg>'
    data = base64.b64encode(code.encode()).decode()
    return f'<img class="{css}" width="{width}" src="data:image/svg+xml;base64,{data}" alt="">'


def icon(name, width=44):
    paths = {
        "chat": '<path d="M6 8H34V27H19L11 34V27H6Z"/><path d="M13 15H27M13 21H22"/>',
        "quiz": '<rect x="9" y="6" width="23" height="29" rx="4"/><path d="M14 16l3 3 6-6M14 27H27"/>',
        "timer": '<circle cx="20" cy="23" r="13"/><path d="M20 15V23L26 26M16 5H24"/>',
        "chart": '<path d="M6 35H35M11 30V22M20 30V14M29 30V7"/>',
    }
    return svg('<circle cx="25" cy="25" r="13" fill="#E9B12B" opacity="0.5"/>'
               f'<g fill="none" stroke="#087B83" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">{paths[name]}</g>',
               width=width)


LOGO = ('<path d="M33 22C24 6 6 8 6 22S24 38 33 22C42 6 60 8 60 22S42 38 33 22Z" fill="none" stroke="#087B83" stroke-width="7"/>'
        '<circle cx="18" cy="22" r="5" fill="#E9B12B"/><circle cx="48" cy="22" r="5" fill="#E9B12B"/>')
STUDENT = ('<circle cx="175" cy="125" r="105" fill="#E9B12B"/>'
           '<circle cx="170" cy="80" r="36" fill="#10383C"/><circle cx="170" cy="92" r="26" fill="#F3C9A5"/>'
           '<path d="M115 190Q120 125 170 125T225 190Z" fill="#087B83"/>'
           '<path d="M108 190L126 145H214L232 190Z" fill="#FFFFFF" stroke="#10383C" stroke-width="4"/>'
           '<path d="M35 193H315" stroke="#10383C" stroke-width="9" stroke-linecap="round"/>'
           '<rect x="250" y="160" width="52" height="13" rx="3" fill="#087B83"/>'
           '<rect x="256" y="175" width="52" height="14" rx="3" fill="#FFFFFF" stroke="#10383C" stroke-width="3"/>'
           '<rect x="42" y="158" width="28" height="33" rx="6" fill="#FFFFFF" stroke="#10383C" stroke-width="3"/>'
           '<path d="M50 40l6 16 16 6-16 6-6 16-6-16-16-6 16-6Z" fill="#087B83"/>'
           '<circle cx="300" cy="55" r="12" fill="#087B83"/>')


# ---------- State ----------
st.set_page_config(page_title="InfiLearn", page_icon=":material/all_inclusive:", layout="wide")

defaults = {"page": "Home", "messages": [], "history": {}, "sessions": [], "tasks": [], "activity": [],
            "cards": [], "card_i": 0, "flipped": False, "quiz": None, "result": None, "round": 0,
            "notes": "", "timer_end": None, "timer_left": None, "timer_mode": "Focus",
            "name": "", "goal": 4, "pending": None,
            "mins": {"Focus": 25, "Short break": 5, "Long break": 15}}
for key, value in defaults.items():
    st.session_state.setdefault(key, value)
st.session_state.setdefault("quote", random.choice(QUOTES))
st.session_state.setdefault("dark", st.query_params.get("theme") == "dark")

dark = st.session_state.dark
bg, card, ink, soft, line = (("#0C1F22", "#143136", "#EAF6F6", "#17383D", "#2B555B") if dark
                             else ("#F7FAFA", "#FFFFFF", "#203638", "#DDF3F2", "#D5E9E8"))

# ---------- Style ----------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Righteous&display=swap');
.stApp {background: __BG__; color: __INK__;}
header[data-testid="stHeader"] {background: __BG__;}
.block-container {max-width: 1100px; padding-top: 3.5rem;}
.stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, [data-testid="stMetricValue"] {color: __INK__;}
section[data-testid="stSidebar"] {background: __SOFT__;}
.stApp input, .stApp textarea, [data-baseweb="input"], [data-baseweb="base-input"], [data-testid="stChatInput"] > div,
[data-testid="stFileUploaderDropzone"], [data-testid="stPopoverBody"] {background: __CARD__ !important; color: __INK__ !important;}
.brand {font-family: 'Righteous', sans-serif; font-size: clamp(42px, 8vw, 68px); color: #087B83; display: flex; flex-wrap: wrap; align-items: center; gap: 8px;}
.brand span {color: #C08A0A;}
.stButton button, .stDownloadButton button {border-radius: 30px; background: #087B83; border: 2px solid #087B83; transition: 0.2s;}
.stButton button p, .stDownloadButton button p {color: #FFFFFF; font-weight: 600;}
.stButton button:hover {background: #10383C; border-color: #E9B12B; transform: translateY(-2px);}
.stFormSubmitButton button, [data-testid="stFileUploaderDropzone"] button {background: #087B83 !important; border: 2px solid #087B83 !important; border-radius: 30px;}
.stFormSubmitButton button *, [data-testid="stFileUploaderDropzone"] button * {color: #FFFFFF !important;}
[data-testid="stFileUploaderDropzone"] small, [data-testid="stFileUploaderDropzone"] span, [data-testid="stFileUploaderDropzoneInstructions"] * {color: __INK__ !important;}
section[data-testid="stSidebar"] [role="radiogroup"] {gap: 6px; width: 100%;}
section[data-testid="stSidebar"] [role="radiogroup"] label {width: 100%; padding: 8px 12px; border-radius: 14px; background: __CARD__;}
section[data-testid="stSidebar"] [role="radiogroup"] label:hover {outline: 2px solid #E9B12B;}
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {background: #087B83;}
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) * {color: #FFFFFF !important;}
.st-key-robotbox, .st-key-askbox {background: linear-gradient(135deg, __SOFT__, __CARD__); border: 3px solid #E9B12B; border-radius: 26px; padding: 18px; box-shadow: 0 10px 26px #087B8330;}
.st-key-robotbox input, .st-key-askbox input {font-size: 18px; padding: 14px;}
.stButton button:disabled {opacity: 0.5;}
[data-testid="InputInstructions"] {display: none;}
.hero {display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 20px; background: linear-gradient(135deg, __SOFT__, __CARD__); border: 1px solid __LINE__; border-radius: 28px; padding: clamp(20px, 5vw, 48px); margin: 12px 0; animation: up 0.7s ease;}
.hero > div {flex: 1; min-width: 240px;}
.hero .small {color: #087B83; font-weight: 700; letter-spacing: 1px; font-size: 13px;}
.hero .big {font-family: 'Righteous', sans-serif; font-size: clamp(32px, 6vw, 58px); line-height: 1.15; color: __INK__;}
.art {width: 340px; max-width: 100%; animation: float 5s ease-in-out infinite;}
.card {background: __CARD__; color: __INK__; border: 1px solid __LINE__; border-radius: 22px; padding: 20px; margin-bottom: 10px; box-shadow: 0 6px 18px #10383C12; transition: 0.25s; animation: up 0.6s ease; overflow-wrap: anywhere;}
.card:hover {transform: translateY(-5px); border-color: #E9B12B;}
.flash {min-height: 180px; display: flex; align-items: center; justify-content: center; text-align: center; font-size: 22px;}
.back {background: __SOFT__; animation: flipb 0.5s ease;}
.front {animation: flipf 0.5s ease;}
.bar {display: flex; align-items: center; gap: 10px; margin: 8px 0;}
.bar b {width: 34%; overflow-wrap: anywhere;}
.track {flex: 1; background: __SOFT__; border-radius: 20px; height: 16px; overflow: hidden;}
.fill {display: block; height: 100%; background: linear-gradient(90deg, #087B83, #E9B12B); animation: grow 1s ease;}
.profile {display: flex; align-items: center; gap: 12px; background: __CARD__; color: __INK__; border: 1px solid __LINE__; border-radius: 18px; padding: 12px; margin-bottom: 8px; overflow-wrap: anywhere;}
.avatar {flex: none; width: 52px; height: 52px; border-radius: 50%; background: #087B83; color: #FFFFFF; border: 3px solid #E9B12B; display: flex; align-items: center; justify-content: center; font-size: 22px; font-weight: 700;}
.clock {font-family: 'Righteous', sans-serif; font-size: clamp(54px, 12vw, 96px); text-align: center; color: #087B83;}
.foot {background: #10383C; border-radius: 26px; padding: 26px; text-align: center; margin-top: 36px;}
.foot div {color: #FFFFFF; margin: 6px 0;}
.foot .q {font-family: 'Righteous', sans-serif; font-size: 20px; color: #E9B12B;}
@keyframes up {from {opacity: 0; transform: translateY(18px);} to {opacity: 1; transform: none;}}
@keyframes float {50% {transform: translateY(-12px);}}
@keyframes grow {from {width: 0;}}
@keyframes flipf {from {transform: rotateY(90deg);}}
@keyframes flipb {from {transform: rotateY(-90deg);}}
</style>
"""
for key, value in {"__BG__": bg, "__INK__": ink, "__SOFT__": soft, "__CARD__": card, "__LINE__": line}.items():
    CSS = CSS.replace(key, value)
st.markdown(CSS, unsafe_allow_html=True)

DARK_CSS = """
<style>
[data-testid="stAlert"] > div, [data-testid="stAlertContainer"] {background: #1D4248 !important; border: 1px solid #3F7C84;}
[data-testid="stAlert"] *, [data-testid="stAlertContainer"] * {color: #EAF6F6 !important;}
[data-testid="stCheckbox"] label:has(input:not(:checked)) > div:first-of-type {background-color: #5F8B90 !important; border-color: #A9D3D6 !important;}
.stApp input::placeholder, .stApp textarea::placeholder {color: #9FC3C6 !important; -webkit-text-fill-color: #9FC3C6; opacity: 1;}
[data-testid="stDateInput"] div, [data-testid="stDateInput"] span, [data-testid="stDateInput"] button, [data-testid="stNumberInput"] button {background-color: #143136 !important; color: #EAF6F6 !important;}
[data-testid="stDateInput"] svg, [data-testid="stNumberInput"] button svg {fill: #EAF6F6; color: #EAF6F6;}
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary * {color: #EAF6F6 !important;}
[data-testid="stExpander"] details, [data-testid="stExpander"] summary {background: #143136 !important;}
[data-testid="stExpander"] summary:hover {background: #1D4248 !important;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {background: #143136;}
[data-testid="stChatInput"] > div {border: 1px solid #6FD3D9 !important;}
[data-testid="stChatInput"] button {color: #FFFFFF !important; background: #087B83 !important; opacity: 1 !important;}
[data-testid="stChatInput"] button svg {color: #FFFFFF !important;}
[data-testid="stChatInput"] canvas {filter: brightness(0) invert(1);}
</style>
"""
if dark:
    st.markdown(DARK_CSS, unsafe_allow_html=True)

code_bg, code_text, code_key = ("#143136", "#EAF6F6", "#6FD3D9") if dark else ("#EEF5F5", "#203638", "#087B83")
st.markdown(f"""
<style>
[data-testid="stCode"] pre, [data-testid="stMarkdownContainer"] pre {{background: {code_bg} !important; border: 1px solid {code_key}55; border-radius: 12px;}}
[data-testid="stCode"] code, [data-testid="stCode"] code span, [data-testid="stMarkdownContainer"] pre code span {{color: {code_text} !important; background: transparent !important;}}
[data-testid="stCode"] code .token.keyword, [data-testid="stMarkdownContainer"] pre .token.keyword {{color: {code_key} !important; font-weight: 700;}}
[data-testid="stMarkdownContainer"] :not(pre) > code {{background: {code_bg} !important; color: {code_key} !important;}}
[data-testid="stCode"] button {{background: {code_bg} !important; color: {code_text} !important;}}
</style>
""", unsafe_allow_html=True)


def box(content, css=""):
    st.markdown(f'<div class="card {css}">{content}</div>', unsafe_allow_html=True)


def safe(text):
    return html.escape(str(text)).replace("\n", "<br>")


def bars(rows, suffix=""):
    top = max([v for _, v in rows] + [100 if suffix == "%" else 1])
    out = "".join(
        f'<div class="bar"><b>{safe(n)}</b><div class="track"><span class="fill" style="width:{v / top * 100:.0f}%"></span></div>{v:.0f}{suffix}</div>'
        for n, v in rows)
    box(out)


# ---------- Top menu ----------
def set_theme():
    st.query_params["theme"] = "dark" if st.session_state.dark else "light"


st.markdown(f'<div class="brand">{svg(LOGO, "0 0 66 44", 100)}<div>Infi<span>Learn</span></div></div>',
            unsafe_allow_html=True)

def save_name():
    st.session_state.name = st.session_state.name_input


def remove_notes():
    st.session_state.notes = ""
    st.session_state.pop("overview", None)
    st.session_state.pop("overview_for", None)
    st.session_state.upload_key = st.session_state.get("upload_key", 0) + 1


def show_notes():
    st.session_state.page = "Study Tools"
    st.session_state.tool_tab = "Notes Summary"


with st.sidebar:
    name = st.session_state.name.strip()
    st.markdown(
        f'<div class="profile"><div class="avatar">{safe(name[:1].upper() or "?")}</div>'
        f'<div><b>{safe(name or "Guest learner")}</b><br>Quizzes: {len(st.session_state.history)} · Streak: {streak()}</div></div>',
        unsafe_allow_html=True)
    with st.expander("Edit profile", expanded=not name):
        st.session_state.name_input = st.session_state.name
        st.text_input("Your name", key="name_input", max_chars=30, on_change=save_name)
    st.markdown("**Menu**")
    st.radio("Menu", PAGES, key="page", label_visibility="collapsed",
             format_func=lambda p: f":material/{NAV_ICONS[p]}: {p}")
    st.divider()
    st.header("My notes")
    file = st.file_uploader("Upload notes (PDF or TXT)", type=["pdf", "txt"],
                            key=f"notes-file-{st.session_state.get('upload_key', 0)}")
    if file:
        try:
            st.session_state.notes = read_notes(file)
            st.session_state.had_file = True
        except Exception:
            st.error("This file couldn't be read.")
    elif st.session_state.pop("had_file", False):
        st.session_state.notes = ""
    if st.session_state.notes.strip():
        if st.session_state.get("overview_for") != hash(st.session_state.notes):
            with st.spinner("Reading your notes..."):
                st.session_state.overview = ask_ai(
                    "You are a friendly tutor. Do not greet or add an introduction. Using only these notes, write two sections. "
                    "'### Summary': 5 to 8 short bullet points in simple words. "
                    "'### Important topics': the key topics, most important first, each with a 1 or 2 line "
                    "easy explanation.\n\nNotes:\n" + st.session_state.notes[:MAX_NOTES])
            st.session_state.overview_for = hash(st.session_state.notes)
        for view in ("Summary", "Important topics"):
            st.button(view, on_click=show_notes, use_container_width=True)
        st.button("Remove notes", on_click=remove_notes)
    elif file:
        st.warning("No text found. Scanned PDFs don't work.")
    st.divider()
    st.toggle("Dark mode", key="dark", on_change=set_theme)

notes = st.session_state.notes


# ---------- Pages ----------
ROBOT = ('<circle cx="100" cy="105" r="88" fill="#E9B12B" opacity="0.35"/>'
         '<path d="M100 45V22" stroke="#10383C" stroke-width="5"/><circle cx="100" cy="18" r="10" fill="#E9B12B"/>'
         '<rect x="28" y="78" width="16" height="34" rx="8" fill="#10383C"/><rect x="156" y="78" width="16" height="34" rx="8" fill="#10383C"/>'
         '<rect x="40" y="45" width="120" height="96" rx="34" fill="#087B83"/>'
         '<rect x="54" y="62" width="92" height="62" rx="24" fill="#FFFFFF"/>'
         '<ellipse cx="79" cy="88" rx="9" ry="11" fill="#10383C"><animate attributeName="ry" values="11;11;1;11" keyTimes="0;0.9;0.95;1" dur="4s" repeatCount="indefinite"/></ellipse>'
         '<ellipse cx="121" cy="88" rx="9" ry="11" fill="#10383C"><animate attributeName="ry" values="11;11;1;11" keyTimes="0;0.9;0.95;1" dur="4s" repeatCount="indefinite"/></ellipse>'
         '<circle cx="68" cy="106" r="6" fill="#F7A6A0"/><circle cx="132" cy="106" r="6" fill="#F7A6A0"/>'
         '<path d="M86 106Q100 119 114 106" stroke="#10383C" stroke-width="4" fill="none" stroke-linecap="round"/>'
         '<path d="M62 192Q64 146 100 146T138 192Z" fill="#087B83"/><circle cx="100" cy="170" r="10" fill="#E9B12B"/>')


def copy_button(text):
    data = json.dumps(text).replace("<", "\\u003c")
    page = """<!DOCTYPE html>
<body style="margin:0;text-align:right;background:transparent">
<button id="b" title="Copy answer" aria-label="Copy answer" style="background:#087B83;color:#fff;border:0;border-radius:10px;padding:6px 10px;cursor:pointer;font:14px sans-serif">
<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" style="vertical-align:-3px"><rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/></svg>
<span id="t"></span></button>
<script>
const text = __TEXT__, label = document.getElementById("t");
function oldCopy() {
  const box = document.createElement("textarea");
  box.value = text; document.body.appendChild(box); box.select();
  const ok = document.execCommand("copy"); box.remove(); return ok;
}
function done(ok) { label.textContent = ok ? "Copied" : "Copy failed"; setTimeout(() => label.textContent = "", 1500); }
document.getElementById("b").onclick = () => {
  if (navigator.clipboard) navigator.clipboard.writeText(text).then(() => done(true), () => done(oldCopy()));
  else done(oldCopy());
};
</script></body>""".replace("__TEXT__", data)
    if hasattr(st, "iframe"):
        st.iframe(page, height=40)
    else:
        components.html(page, height=40)


NOTES_TASKS = {
    "Explain my notes": "Explain these notes at the level of the notes. Go topic by topic in the same "
                        "order, clearly and accurately, with an example where it helps. Finish with key points.",
    "Summarise my notes": "Summarise these notes for quick revision with short headings and bullet points.",
}
TUTOR_STYLE = (
    "You are an academic tutor for students at every level, from LKG (kindergarten) to master's degree. "
    "Give accurate, textbook-quality answers in clear, formal English with the correct technical terms. "
    "Match the depth to the level of the question, or to the class or course the student mentions. "
    "For LKG and primary classes use very simple words; otherwise never write in a childish way. No greetings, praise, emojis, chatty remarks or closing questions. "
    "Start directly with the answer. Do not use childish analogies, and give an example only when "
    "it is asked for or truly needed. Choose the structure from the content of this question: "
    "a paragraph, points, steps, a table, a formula or code. Do not repeat a fixed template."
)


def answer_style(question):
    q = question.lower().strip()
    if re.search(r"\b(difference|differentiate|compare|vs|versus)\b", q):
        return "Use a small comparison table, then say when to use each."
    if re.search(r"\b(code|program)\b", q):
        return "Give the code first, then explain the important lines."
    if re.search(r"\b(solve|calculate)\b", q):
        return "Show the working step by step, then the final answer."
    if re.search(r"\b(advantages?|disadvantages?|limitations?|pros|cons)\b", q):
        return "List only the points asked for, one line each."
    if q.startswith("why"):
        return "Explain the reason in a short, connected explanation without headings."
    if q.startswith(("how do", "how to", "how can")):
        return "Give clear numbered steps."
    if q.startswith(("is ", "are ", "can ", "does ", "do ")):
        return "Start with yes, no or it depends, then give the reason briefly."
    if q.startswith(("what is", "what are", "define")):
        return "Give a precise formal definition first, then only the key explanation this term needs."
    return "Choose whatever length and layout suit this question best."


def answer(question, use_notes):
    messages = st.session_state.messages
    follow_up = question.startswith("Explain your last answer")
    if follow_up:
        last = messages[-1]["text"] if messages else ""
        prompt = f"{TUTOR_STYLE}\n\nYour last answer:\n{last}\n\nStudent's request: {question}"
    else:
        # Shorten earlier messages to plain text so their layout isn't copied
        recent = "\n".join(f"{m['role']}: {' '.join(m['text'].split())[:300]}" for m in messages[-4:])
        prompt = (f"{TUTOR_STYLE}\n{answer_style(question)}\n\n"
                  f"Earlier chat (for context only):\n{recent}\n\nQuestion: {question}")
    found = []
    if question in NOTES_TASKS:
        prompt = (f"{TUTOR_STYLE}\nUse only the information in these notes, apart from simple examples. "
                  f"{NOTES_TASKS[question]}\n\nNotes:\n{st.session_state.notes[:MAX_NOTES]}")
    elif use_notes and not follow_up:
        found = find_relevant(notes, question)
        prompt = (prompt + "\n\nUse only these notes. If the answer is not there, say so.\n" + "\n\n".join(found)
                  if found else None)
    reply = ask_ai(prompt) if prompt else NOT_FOUND
    if reply:
        messages.append({"role": "user", "text": question})
        messages.append({"role": "assistant", "text": reply, "source": found})
        log("Asked the AI Tutor")
    return reply


def send_question(key):
    sent = st.session_state[key]
    if sent.audio:
        # A recording is only turned into text, so it can be edited before asking
        said = ask_ai([types.Part.from_bytes(data=sent.audio.getvalue(), mime_type="audio/wav"),
                       "Write down the question spoken in this recording. Output only the question. "
                       "If no speech is heard, output nothing."])
        if said is not None:
            st.session_state[f"{key}_draft"] = f"{sent.text} {said.strip()}".strip()
            if not st.session_state[f"{key}_draft"]:
                st.warning("I couldn't hear a question. Please record again.")
    elif sent.text.strip():
        st.session_state.pending = sent.text.strip()
        st.session_state.page = "AI Tutor"


def ask_box(key):
    draft = st.session_state.pop(f"{key}_draft", None)
    if draft:
        st.session_state[key] = draft
    st.chat_input("Type your doubt, or tap the mic and speak", accept_audio=True,
                  key=key, on_submit=send_question, args=(key,))
    st.caption("Voice: tap the mic, speak, press Enter to stop. Check the text, then press Enter to ask.")


def home():
    name = safe(st.session_state.name) or "there"
    with st.container(key="robotbox"):
        a, b = st.columns([1, 3])
        a.markdown(svg(ROBOT, "0 0 200 200", 190, "art"), unsafe_allow_html=True)
        with b:
            st.markdown(f"### Hi {name}! I'm Infi, your AI tutor.")
            ask_box("home_q")
    st.markdown(
        '<div class="hero"><div><div class="small">YOUR PERSONAL AI LEARNING COMPANION</div>'
        '<div class="big">Learn Smarter.<br>Grow Faster.</div>'
        f'<p>Hi {name}! Solve doubts, take quizzes and study without distractions.</p></div>'
        f'{svg(STUDENT, "0 0 340 240", 340, "art")}</div>', unsafe_allow_html=True)
    a, b = st.columns(2)
    a.button("Explore AI Tutor", on_click=goto, args=("AI Tutor",), use_container_width=True)
    b.button("Start Learning", on_click=goto, args=("Quiz Arena",), use_container_width=True)
    features = [("chat", "AI Tutor", "Ask anything, learn everything."),
                ("quiz", "Quiz Arena", "Challenge your knowledge."),
                ("timer", "Study Tools", "Make every minute count."),
                ("chart", "My Progress", "Track your learning journey.")]
    for col, (pic, title, text) in zip(st.columns(4), features):
        with col:
            box(f"{icon(pic)}<br><b>{title}</b><br>{text}")
            st.button("Open", key=f"open-{title}", on_click=goto, args=(title,), use_container_width=True)


def tutor():
    st.subheader("AI Tutor")
    messages = st.session_state.messages
    use_notes = st.toggle("Answer from my notes", value=bool(notes.strip()), disabled=not notes.strip())
    with st.container(key="askbox"):
        ask_box("tutor_ask")
    picked = st.session_state.pending
    st.session_state.pending = None
    if notes.strip():
        for col, task in zip(st.columns(2), NOTES_TASKS):
            if col.button(task, use_container_width=True):
                picked = task
    a, b, c = st.columns(3)
    if messages and messages[-1]["text"] != NOT_FOUND:
        if a.button("Explain more simply", use_container_width=True):
            picked = "Explain your last answer in much simpler words."
        if b.button("Step by step", use_container_width=True):
            picked = "Explain your last answer step by step."
    if messages and c.button("Clear chat", use_container_width=True):
        messages.clear()
        st.rerun()

    live = st.container()
    if not messages:
        box("Hi! I'm Infi. Ask me anything, even if it feels like a small doubt. We'll figure it out together.")
    for i in range(len(messages) - 2, -1, -2):
        for m in messages[i:i + 2]:
            with st.chat_message(m["role"]):
                if m["role"] == "assistant":
                    copy_button(m["text"])
                st.markdown(m["text"])
                if m.get("source"):
                    with st.expander("Show source from your notes"):
                        for n, passage in enumerate(m["source"], 1):
                            box(f"<b>Passage {n}</b><br>{safe(passage)}")

    question = picked
    if not question:
        return
    with live:
        with st.chat_message("user"):
            st.markdown(question)
        with st.spinner("Thinking..."):
            reply = answer(question, use_notes)
    if reply:
        st.rerun()


def valid_quiz(items):
    return isinstance(items, list) and items and all(
        isinstance(q, dict) and q.get("question") and isinstance(q.get("options"), list)
        and isinstance(q.get("answer"), int) and 0 <= q["answer"] < len(q["options"]) for q in items)


def arena():
    st.subheader("Quiz Arena")
    with st.form("quiz-form", border=False):
        topic = st.text_input("Quiz topic (optional with notes)", placeholder="For example: Python loops", key="quiz_topic")
        level = st.radio("Difficulty", ["Beginner", "Intermediate", "Advanced"], horizontal=True, key="quiz_level")
        from_notes = st.toggle("Make questions from my notes", value=bool(notes.strip()), disabled=not notes.strip())
        clicked = st.form_submit_button("Create quiz")
    auto = st.session_state.pop("autostart", False)
    if clicked:
        st.session_state.lesson = None
    focus = "" if topic.strip() == "My notes" else topic.strip()
    if auto:
        st.session_state.lesson = None
    if auto and focus:
        with st.spinner("Preparing your lesson..."):
            lesson = ask_ai(f"Teach the topic '{topic}' to a student in very simple language. "
                            "Do not greet or introduce yourself. Use these headings: Definition, "
                            "Key points (3 to 5 bullets), Example. Keep it under 200 words.")
        if lesson:
            st.session_state.lesson = {"topic": topic.strip(), "text": lesson}
    if auto or clicked:
        if not focus and not from_notes:
            st.warning("Type a topic or upload notes first.")
        else:
            source = "\nUse only these notes:\n" + notes[:MAX_NOTES] if from_notes else ""
            with st.spinner("Creating your quiz..."):
                items = ask_ai(
                    f"Make 5 {level} level multiple choice questions on {focus or 'the main points of these notes'}. Return a JSON list. "
                    'Each item: {"question": "...", "options": ["...", "...", "...", "..."], "answer": 0, '
                    '"explanation": "one short line"} where answer is the position of the correct option, '
                    "starting from 0." + source, as_json=True)
            if valid_quiz(items):
                st.session_state.round += 1
                st.session_state.quiz = {"topic": focus or "My notes", "items": items}
                st.session_state.result = None
            elif items is not None:
                st.error("The quiz came out wrong. Please try again.")

    lesson = st.session_state.get("lesson")
    if lesson:
        with st.container(border=True):
            st.markdown(f"**Learn first: {lesson['topic']}**")
            st.markdown(lesson["text"])
        st.write("**Now test yourself**")

    quiz = st.session_state.quiz
    if not quiz:
        box(f"{icon('quiz')}<br>No quiz yet. Pick a topic and press Create quiz.")
        return
    items = quiz["items"]

    if st.session_state.result is None:
        picks = []
        for i, q in enumerate(items):
            with st.container(border=True):
                picks.append(st.radio(f"{i + 1}. {q['question']}", q["options"], index=None,
                                      key=f"q-{st.session_state.round}-{i}"))
        done = sum(p is not None for p in picks)
        st.progress(done / len(items), text=f"{done} of {len(items)} answered")
        if st.button("Submit quiz"):
            if done < len(items):
                st.warning("Answer every question first.")
            else:
                score = sum(p == q["options"][q["answer"]] for q, p in zip(items, picks))
                st.session_state.result = {"picks": picks, "score": score}
                st.session_state.history[str(time.time())] = {
                    "topic": quiz["topic"], "score": score * 100 / len(items), "date": today()}
                log(f"Finished a quiz on {quiz['topic']}")
                if score / len(items) >= 0.8:
                    st.session_state.celebrate = True
                st.rerun()
    else:
        result = st.session_state.result
        percent = result["score"] * 100 / len(items)
        if st.session_state.pop("celebrate", False):
            st.balloons()
        box(f"<b>Score: {result['score']} out of {len(items)}</b>")
        for i, (q, pick) in enumerate(zip(items, result["picks"])):
            right = q["options"][q["answer"]]
            why = q.get("explanation", "")
            if pick == right:
                st.success(f"{i + 1}. {q['question']}\n\nCorrect: {right}. {why}")
            else:
                st.error(f"{i + 1}. {q['question']}\n\nYou chose {pick}. Correct: {right}. {why}")
        if percent < 60:
            st.warning(f"Revise this topic next: {quiz['topic']}")
            st.button("Practise this topic", key="practise-result", on_click=practise,
                      args=(quiz["topic"], "Beginner"))
        else:
            st.info("Good job! Try a harder level or a new topic.")


def reset_timer():
    st.session_state.timer_end = None
    st.session_state.timer_left = None


@st.fragment(run_every=1)
def focus_timer():
    s = st.session_state
    st.radio("Session", list(s.mins), key="mode_pick", horizontal=True,
             index=list(s.mins).index(s.timer_mode))
    if s.mode_pick != s.timer_mode:
        s.timer_mode = s.mode_pick
        reset_timer()
    minutes = st.number_input(f"{s.timer_mode} length in minutes", 1, 180, s.mins[s.timer_mode],
                              key=f"mins-{s.timer_mode}", disabled=bool(s.timer_end))
    if minutes != s.mins[s.timer_mode]:
        s.mins[s.timer_mode] = minutes
        reset_timer()
    full = s.mins[s.timer_mode] * 60
    if s.timer_end:
        left = max(0, round(s.timer_end - time.time()))
    else:
        left = s.timer_left if s.timer_left is not None else full
    if s.timer_end and left == 0:
        if s.timer_mode == "Focus":
            s.sessions.append({"date": today(), "minutes": s.mins["Focus"]})
            log("Completed a focus session")
        reset_timer()
        st.toast("Time's up! Great work.")
        left = full
    st.markdown(f'<div class="clock">{left // 60:02d}:{left % 60:02d}</div>', unsafe_allow_html=True)
    st.progress(1 - left / full)
    a, b, c = st.columns(3)
    if a.button("Start", use_container_width=True) and not s.timer_end:
        s.timer_end = time.time() + left
        st.rerun(scope="fragment")
    if b.button("Pause", use_container_width=True) and s.timer_end:
        s.timer_left, s.timer_end = left, None
        st.rerun(scope="fragment")
    if c.button("Reset", use_container_width=True):
        reset_timer()
        st.rerun(scope="fragment")
    count = sum(x["date"] == today() for x in s.sessions)
    st.write(f"Today: {count} of {s.goal} focus sessions")


def flashcards():
    s = st.session_state
    st.write("Upload notes in the sidebar, or type a topic.")
    with st.form("flashcard-form", border=False):
        topic = st.text_input("Flashcard topic (optional if notes are uploaded)")
        clicked = st.form_submit_button("Generate flashcards")
    if clicked:
        if not topic.strip() and not notes.strip():
            st.warning("Type a topic or upload notes first.")
        else:
            source = "\nUse only these notes:\n" + notes[:MAX_NOTES] if notes.strip() else ""
            with st.spinner("Making cards..."):
                items = ask_ai(f"Make 8 study flashcards on {topic or 'these notes'}. Return a JSON list of "
                               '{"front": "question", "back": "short answer"}.' + source, as_json=True)
            if isinstance(items, list) and items and all(
                    isinstance(c, dict) and "front" in c and "back" in c for c in items):
                s.cards = [{"front": c["front"], "back": c["back"], "learned": False} for c in items]
                s.card_i, s.flipped = 0, False
                log("Made flashcards")
            elif items is not None:
                st.error("The cards came out wrong. Please try again.")
    if not s.cards:
        return
    revise = st.toggle("Revision mode: only cards not learned")
    deck = [c for c in s.cards if not (revise and c["learned"])]
    st.write(f"Learned {sum(c['learned'] for c in s.cards)} of {len(s.cards)}")
    if not deck:
        st.success("You've learned every card!")
        return
    s.card_i %= len(deck)
    current = deck[s.card_i]
    side = "back" if s.flipped else "front"
    box(safe(current[side]), f"flash {side}")
    a, b, c = st.columns(3)
    if a.button("Flip", use_container_width=True):
        s.flipped = not s.flipped
        st.rerun()
    if b.button("Unmark" if current["learned"] else "Mark learned", use_container_width=True):
        current["learned"] = not current["learned"]
        s.flipped = False
        st.rerun()
    if c.button("Next", use_container_width=True):
        s.card_i += 1
        s.flipped = False
        st.rerun()


def planner():
    s = st.session_state
    s.goal = st.number_input("Daily focus sessions goal", 1, 12, s.goal)
    with st.form("add-task", clear_on_submit=True):
        text = st.text_input("New study task")
        due = st.date_input("Day", value=date.fromisoformat(today()))
        if st.form_submit_button("Add task") and text.strip():
            s.tasks.append({"id": str(time.time()), "text": text.strip(), "date": due.isoformat(), "done": False})
            st.toast("Task added")
    view = st.radio("Show", ["Today", "Next 7 days", "All"], horizontal=True)
    start = date.fromisoformat(today())
    limit = {"Today": start, "Next 7 days": start + timedelta(days=6), "All": date.max}[view]
    shown = [t for t in sorted(s.tasks, key=lambda t: t["date"])
             if view == "All" or start.isoformat() <= t["date"] <= limit.isoformat()]
    if not shown:
        st.info("No tasks here yet.")
    for t in shown:
        a, b = st.columns([5, 1])
        done = a.checkbox(f"{t['date']}  ·  {t['text']}", value=t["done"], key=f"t-{t['id']}")
        if done != t["done"]:
            t["done"] = done
            if done:
                log(f"Completed task: {t['text']}")
        if b.button("Delete", key=f"d-{t['id']}"):
            s.tasks.remove(t)
            st.rerun()


def summary():
    if not notes.strip():
        box(f"{icon('chat')}<br>Upload notes in the sidebar to get a summary.")
        return
    if len(notes) > MAX_NOTES:
        st.info("Your notes are long, so this covers only the first part.")
    if st.session_state.get("overview"):
        st.markdown(st.session_state.overview)
    elif st.button("Try again"):
        st.session_state.pop("overview_for", None)
        st.rerun()


def tools():
    st.subheader("Study Tools")
    timer_tab, card_tab, plan_tab, sum_tab = st.tabs(
        ["Focus Zone", "Flashcards", "Study Planner", "Notes Summary"], key="tool_tab", on_change="rerun")
    with timer_tab:
        focus_timer()
    with card_tab:
        flashcards()
    with plan_tab:
        planner()
    with sum_tab:
        summary()


def practise(topic, level):
    st.session_state.quiz_topic = topic
    st.session_state.quiz_level = level
    st.session_state.quiz = None
    st.session_state.result = None
    st.session_state.autostart = True
    st.session_state.page = "Quiz Arena"


def study_next():
    st.write("**What to study next**")
    topics = {}
    for h in st.session_state.history.values():
        name = h["topic"].strip()
        topics.setdefault(name.lower(), (name, []))[1].append(h["score"])
    if not topics:
        st.info("Take a quiz to get your study suggestions.")
        return
    ranked = sorted(((sum(v) / len(v), name, len(v)) for name, v in topics.values()))
    weak = [t for t in ranked if t[0] < 80][:3]
    if not weak:
        st.success("All your topics average 80% or more. Try the Advanced level or a new topic.")
        return
    for i, (average, name, tries) in enumerate(weak):
        level = "Beginner" if average < 60 else "Intermediate"
        a, b = st.columns([3, 1])
        with a:
            box(f"<b>{i + 1}. {safe(name)}</b><br>Average {average:.0f}% from {tries} quiz(zes). "
                f"Suggested level: {level}")
        b.button("Practise", key=f"practise-{i}", on_click=practise, args=(name, level),
                 use_container_width=True)


def progress():
    s = st.session_state
    st.subheader(f"Welcome, {s.name or 'learner'}")
    scores = [h["score"] for h in s.history.values()]
    stats = [("Quizzes", len(scores)),
             ("Average score", f"{sum(scores) / len(scores):.0f}%" if scores else "-"),
             ("Focus sessions", len(s.sessions)),
             ("Study minutes", sum(x["minutes"] for x in s.sessions)),
             ("Day streak", streak())]
    for col, (label, value) in zip(st.columns(5), stats):
        with col:
            box(f"{label}<br><span style='font-size:30px;font-weight:700'>{value}</span>")

    study_next()

    st.write("**Activity in the last 7 days**")
    start = date.fromisoformat(today())
    days = [start - timedelta(days=i) for i in range(6, -1, -1)]
    bars([(d.strftime("%a %d"), sum(a["date"] == d.isoformat() for a in s.activity)) for d in days])

    if s.history:
        st.write("**Average quiz score by topic**")
        topics = {}
        for h in s.history.values():
            topics.setdefault(h["topic"], []).append(h["score"])
        bars([(t, sum(v) / len(v)) for t, v in topics.items()], "%")

    st.write("**Achievements**")
    badges = [("First Step", "Finish 1 quiz", len(scores) >= 1),
              ("Sharp Mind", "Score 80% or more", any(x >= 80 for x in scores)),
              ("Deep Focus", "Finish 4 focus sessions", len(s.sessions) >= 4),
              ("On Fire", "3 day streak", streak() >= 3)]
    for col, (title, how, got) in zip(st.columns(4), badges):
        with col:
            box(f"<b>{title}</b><br>{how}<br>{'Unlocked' if got else 'Locked'}")

    st.write("**Recent activity**")
    if not s.activity:
        st.info("Nothing yet. Take a quiz or start a focus session.")
    for a in reversed(s.activity[-6:]):
        st.write(f"{a['date']}: {a['text']}")

    with st.expander("Save or restore my progress"):
        st.write("Progress is lost when the page is refreshed. Download it, then upload it next time.")
        keys = ["history", "sessions", "tasks", "activity", "cards", "name", "goal"]
        st.download_button("Download progress", json.dumps({k: s[k] for k in keys}),
                           "infilearn_progress.json", "application/json")
        saved = st.file_uploader("Saved progress file", type=["json"])
        if saved and st.button("Restore"):
            try:
                data = json.loads(saved.getvalue())
                if not all(isinstance(data[k], type(defaults[k])) for k in keys):
                    raise ValueError
                for k in keys:
                    s[k] = data[k]
                st.rerun()
            except (ValueError, KeyError, TypeError):
                st.error("That isn't an InfiLearn progress file.")


{"Home": home, "AI Tutor": tutor, "Quiz Arena": arena,
 "Study Tools": tools, "My Progress": progress}[st.session_state.page]()

# ---------- Footer ----------
st.markdown(
    f'<div class="foot"><div class="q">{safe(st.session_state.quote)}</div>'
    '<div><b>InfiLearn</b>: your AI learning companion for doubts, quizzes and focused study.</div>'
    '<div>Small steps. Big achievements. Your journey to smarter learning starts here.</div>'
    '<div>InfiLearn · Team SIC/26-27/Team305</div></div>', unsafe_allow_html=True)