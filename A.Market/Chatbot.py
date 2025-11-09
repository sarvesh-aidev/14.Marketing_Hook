# app.py
import os
import json
import hashlib
import random
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import traceback
import warnings

import streamlit as st
from dotenv import load_dotenv
from PyPDF2 import PdfReader
import docx

from langchain_community.vectorstores import FAISS
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document
from langchain.embeddings.base import Embeddings
from sentence_transformers import SentenceTransformer

import google.generativeai as genai

warnings.filterwarnings("ignore")
load_dotenv()

# ---------------------- Config ----------------------
st.set_page_config(page_title="TCS Marketing Hook AI", page_icon="💡", layout="wide")

GEMINI_MODEL_NAME = "gemini-1.5-flash"
LOCAL_EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
DATA_DIR = "Data"
LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)
CHAT_LOG_FILE = os.path.join(LOG_DIR, "chat_logs.jsonl")

HOOKS = [
    "With TCS, transformation isn’t optional—it’s inevitable.",
    "Innovation meets impact when TCS is your partner.",
    "Turning complexity into clarity—that’s the TCS difference.",
    "TCS doesn’t just solve problems, we create possibilities.",
    "Your vision, accelerated by TCS excellence."
]

# ---------------------- Gemini ----------------------
def configure_gemini():
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        return False
    try:
        genai.configure(api_key=api_key)
        return True
    except Exception:
        return False

GEMINI_READY = configure_gemini()

# ---------------------- Embeddings ----------------------
class LocalHFEmbeddings(Embeddings):
    def __init__(self, model_name=LOCAL_EMBED_MODEL):
        self.model = SentenceTransformer(model_name)

    def embed_documents(self, texts):
        return self.model.encode(texts, show_progress_bar=False).tolist()

    def embed_query(self, text):
        return self.model.encode([text])[0].tolist()

@st.cache_resource
def get_embedding_model():
    return LocalHFEmbeddings()

# ---------------------- Data Load ----------------------
def read_pdf(path):
    try:
        reader = PdfReader(path)
        return "\n".join([p.extract_text() or "" for p in reader.pages])
    except:
        return ""

def read_docx(path):
    try:
        doc = docx.Document(path)
        return "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
    except:
        return ""

def load_local_data():
    items = []
    if not os.path.exists(DATA_DIR):
        return items
    for root, _, files in os.walk(DATA_DIR):
        for f in files:
            path = os.path.join(root, f)
            text = ""
            if f.lower().endswith(".pdf"):
                text = read_pdf(path)
            elif f.lower().endswith((".docx", ".doc")):
                text = read_docx(path)
            elif f.lower().endswith(".txt"):
                with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                    text = fh.read()
            if text.strip():
                items.append((text, {"source": f}))
    return items

def scrape_tcs():
    urls = [
        "https://www.tcs.com/insights/case-studies",
        "https://www.tcs.com/what-we-do",
        "https://www.tcs.com/insights/success-stories"
    ]
    docs = []
    for url in urls:
        try:
            r = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200:
                soup = BeautifulSoup(r.text, "html.parser")
                text = "\n".join([p.get_text(" ", strip=True) for p in soup.find_all("p")])
                if text.strip():
                    docs.append((text, {"source": url}))
        except:
            continue
    return docs

@st.cache_resource
def build_vectorstore(_embeddings):
    splitter = RecursiveCharacterTextSplitter(chunk_size=1200, chunk_overlap=150)
    texts, metadatas = [], []

    for text, md in load_local_data() + scrape_tcs():
        chunks = splitter.split_text(text)
        texts.extend(chunks)
        metadatas.extend([md] * len(chunks))

    if not texts:
        return None
    return FAISS.from_texts(texts, _embeddings, metadatas=metadatas)

# ---------------------- Auth ----------------------
class AuthManager:
    def __init__(self, file="users_db.json"):
        self.file = file
        if not os.path.exists(file):
            with open(file, "w") as fh:
                json.dump({}, fh)

    def _load(self):
        try:
            with open(self.file, "r") as fh:
                return json.load(fh)
        except:
            return {}

    def _save(self, users):
        with open(self.file, "w") as fh:
            json.dump(users, fh, indent=2)

    def hash_pwd(self, pwd):
        return hashlib.sha256(("tcs_salt" + pwd).encode()).hexdigest()

    def register(self, user, pwd, email, name):
        users = self._load()
        if user in users:
            return False, "Username exists"
        users[user] = {
            "password": self.hash_pwd(pwd),
            "email": email,
            "name": name,
            "created": datetime.now().isoformat()
        }
        self._save(users)
        return True, "Account created"

    def login(self, user, pwd):
        users = self._load()
        if user not in users:
            return False, "User not found"
        if users[user]["password"] != self.hash_pwd(pwd):
            return False, "Wrong password"
        return True, f"Welcome {users[user]['name']}!"

# ---------------------- Chat ----------------------
def log_chat(user, role, content):
    entry = {"time": datetime.now().isoformat(), "user": user, "role": role, "content": content}
    with open(CHAT_LOG_FILE, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")

def build_prompt(context, q, hook):
    ctx = context[:3000] if context else ""
    return f"""
You are the TCS Conversational Marketing Hook AI.

Context (internal only):
{ctx}

User asked: {q}

Guidelines:
- Answer clearly in a friendly, persuasive tone.
- Use TCS success stories and impact where relevant.
- Highlight efficiency, growth, innovation.
- Never mention raw sources.
- End with this hook: {hook}
"""

def gemini_reply(prompt):
    if not GEMINI_READY:
        return "⚠️ Gemini API not configured."
    try:
        model = genai.GenerativeModel(GEMINI_MODEL_NAME)
        r = model.generate_content(prompt)
        return r.text
    except Exception as e:
        return f"⚠️ Error: {e}"

# ---------------------- UI ----------------------
def init_state():
    for k, v in {"authenticated": False, "username": "", "messages": []}.items():
        if k not in st.session_state:
            st.session_state[k] = v

def login_page(auth):
    st.title("💡 TCS Marketing Hook AI - Login")
    u = st.text_input("Username")
    p = st.text_input("Password", type="password")
    if st.button("Login"):
        ok, msg = auth.login(u, p)
        if ok:
            st.session_state.authenticated = True
            st.session_state.username = u
            st.success(msg)
        else:
            st.error(msg)

    st.markdown("### Register")
    n = st.text_input("Full Name")
    e = st.text_input("Email")
    u2 = st.text_input("New Username")
    p2 = st.text_input("New Password", type="password")
    if st.button("Register"):
        if all([n, e, u2, p2]):
            ok, msg = auth.register(u2, p2, e, n)
            st.success(msg) if ok else st.error(msg)
        else:
            st.error("Fill all fields")

def dashboard_page(store):
    st.header(f"👋 Welcome {st.session_state.username}")
    if st.button("🚪 Logout"):
        st.session_state.authenticated = False
        st.session_state.username = ""
        st.session_state.messages = []
        return

    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    q = st.chat_input("Ask your question...")
    if q:
        st.session_state.messages.append({"role": "user", "content": q})
        log_chat(st.session_state.username, "user", q)
        with st.chat_message("user"):
            st.markdown(q)

        context = ""
        if store:
            try:
                docs = store.similarity_search(q, k=4)
                context = "\n".join([d.page_content for d in docs])
            except:
                context = ""

        hook = random.choice(HOOKS)
        prompt = build_prompt(context, q, hook)

        with st.chat_message("assistant"):
            with st.spinner("💡 TCS AI is thinking..."):
                ans = gemini_reply(prompt)
                st.markdown(ans)

        st.session_state.messages.append({"role": "assistant", "content": ans})
        log_chat(st.session_state.username, "assistant", ans)

# ---------------------- Main ----------------------
def main():
    init_state()
    auth = AuthManager()
    embed = get_embedding_model()
    store = build_vectorstore(embed)

    if not st.session_state.authenticated:
        login_page(auth)
    else:
        dashboard_page(store)

if __name__ == "__main__":
    try:
        main()
    except Exception:
        st.error("Critical Error")
        with st.expander("Details"):
            st.code(traceback.format_exc())
