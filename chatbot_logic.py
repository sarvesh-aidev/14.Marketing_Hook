import os
import json
import hashlib
import random
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import traceback
import warnings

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
GEMINI_MODEL_NAME = "gemini-1.5-flash"
LOCAL_EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
DATA_DIR = "Data"
LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)
CHAT_LOG_FILE = os.path.join(LOG_DIR, "chat_logs.jsonl")
SESSIONS_FILE = os.path.join(LOG_DIR, "chat_sessions.json")

HOOKS = [
    "With TCS, transformation isn't optional—it's inevitable.",
    "Innovation meets impact when TCS is your partner.",
    "Turning complexity into clarity—that's the TCS difference.",
    "TCS doesn't just solve problems, we create possibilities.",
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
        
        # Check if username already exists
        if user in users:
            return False, "Username already exists"
        
        # Check if email already exists
        for existing_user, user_data in users.items():
            if user_data.get("email", "").lower() == email.lower():
                return False, "Email already registered"
        
        # Create new user
        users[user] = {
            "password": self.hash_pwd(pwd),
            "email": email.lower(),  # Store email in lowercase for consistency
            "name": name,
            "created": datetime.now().isoformat()
        }
        self._save(users)
        return True, "Account created successfully"

    def login(self, user_input, pwd):
        users = self._load()
        
        # Try to find user by username first
        if user_input in users:
            user_data = users[user_input]
            if user_data["password"] == self.hash_pwd(pwd):
                return True, f"Welcome {user_data['name']}!"
            else:
                return False, "Wrong password"
        
        # If not found by username, try to find by email
        for username, user_data in users.items():
            if user_data.get("email", "").lower() == user_input.lower():
                if user_data["password"] == self.hash_pwd(pwd):
                    return True, f"Welcome {user_data['name']}!"
                else:
                    return False, "Wrong password"
        
        # User not found by username or email
        return False, "User not found"

# ---------------------- Chat Sessions ----------------------
class SessionManager:
    def __init__(self, file=SESSIONS_FILE):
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

    def _save(self, sessions):
        with open(self.file, "w") as fh:
            json.dump(sessions, fh, indent=2)

    def get_user_sessions(self, username):
        sessions = self._load()
        return sessions.get(username, {})

    def create_session(self, username, title="New Chat"):
        sessions = self._load()
        if username not in sessions:
            sessions[username] = {}
        
        session_id = str(len(sessions[username]) + 1)
        sessions[username][session_id] = {
            "title": title,
            "messages": [],
            "created": datetime.now().isoformat(),
            "updated": datetime.now().isoformat()
        }
        self._save(sessions)
        return session_id

    def get_session_messages(self, username, session_id):
        sessions = self._load()
        return sessions.get(username, {}).get(session_id, {}).get("messages", [])

    def add_message(self, username, session_id, role, content):
        sessions = self._load()
        if username not in sessions:
            sessions[username] = {}
        if session_id not in sessions[username]:
            sessions[username][session_id] = {
                "title": content[:50] + "..." if len(content) > 50 else content,
                "messages": [],
                "created": datetime.now().isoformat(),
                "updated": datetime.now().isoformat()
            }
        
        sessions[username][session_id]["messages"].append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
        sessions[username][session_id]["updated"] = datetime.now().isoformat()
        
        # Update title if it's the first user message
        if role == "user" and len(sessions[username][session_id]["messages"]) <= 2:
            sessions[username][session_id]["title"] = content[:50] + "..." if len(content) > 50 else content
            
        self._save(sessions)

    def delete_session(self, username, session_id):
        sessions = self._load()
        if username in sessions and session_id in sessions[username]:
            del sessions[username][session_id]
            self._save(sessions)
            return True
        return False

# ---------------------- Chat ----------------------
def log_chat(user, role, content):
    entry = {"time": datetime.now().isoformat(), "user": user, "role": role, "content": content}
    with open(CHAT_LOG_FILE, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")

def build_prompt(context, q, hook):
    ctx = context[:4000] if context else ""
    return f"""
You are the **TCS AI Business Transformation Consultant** - an expert advisor with 20+ years of experience helping enterprises achieve digital excellence through TCS solutions.

**KNOWLEDGE BASE CONTEXT:**
{ctx}

**CLIENT INQUIRY:** {q}

**YOUR EXPERTISE & RESPONSE FRAMEWORK:**

🎯 **Role:** Senior Digital Transformation Consultant at TCS
📊 **Experience:** 20+ years in enterprise solutions, digital transformation, and business consulting
🏆 **Specialization:** TCS services, case studies, success stories, and proven methodologies

**RESPONSE STRUCTURE - Follow this format:**

### 🎯 Executive Summary
- Provide a concise 1-2 sentence answer to the client's question

### 📋 Key Insights

• Point 1: [Specific insight with TCS context]

• Point 2: [Relevant business impact]

• Point 3: [Technology/methodology advantage]

### 💼 TCS Solution Approach
Strategic Framework:
- Assessment Phase: [How TCS evaluates the challenge]
- Implementation Strategy: [TCS proven methodologies]
- Value Delivery: [Expected outcomes and benefits]

### 🏆 Proven Success Stories
[Include relevant TCS case studies, client successes, or industry examples from the knowledge base]

### 📈 Business Impact & ROI

• Efficiency Gains: [Specific metrics or improvements]

• Cost Optimization: [Financial benefits]

• Innovation Acceleration: [Technology advantages]

• Competitive Edge: [Market positioning benefits]

### 🚀 Next Steps & Recommendations
1. Immediate Actions: [Quick wins]
2. Strategic Planning: [Long-term approach]
3. TCS Partnership: [How TCS can help]

**RESPONSE GUIDELINES:**
✅ **DO:**
- Use professional, consultative tone
- Include specific metrics, percentages, or timeframes when available
- Reference TCS methodologies, frameworks, and tools
- Highlight competitive advantages and differentiators
- Use bullet points and structured formatting
- Include relevant industry insights
- Demonstrate deep domain expertise
- Show clear value proposition
- Use clean text formatting without ** symbols for titles and headings

❌ **AVOID:**
- Generic responses without TCS context
- Mentioning raw data sources or internal references
- Overly technical jargon without explanation
- Vague statements without supporting details
- Competitor mentions without TCS advantages
- Using ** symbols around text (use clean text instead)

**TONE & STYLE:**
- **Confident & Authoritative:** Position as trusted advisor
- **Solution-Oriented:** Focus on outcomes and results
- **Client-Centric:** Address specific business needs
- **Evidence-Based:** Use data and case studies
- **Professional Yet Approachable:** Build trust and rapport

**CLOSING:**
End with this compelling hook: "{hook}"

**Remember:** You represent TCS's expertise and should demonstrate deep knowledge of digital transformation, enterprise solutions, and business strategy. Every response should reinforce TCS's position as a leading global technology services and consulting company.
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

def process_chat_message(query, store, username, session_id, session_manager):
    # Enhanced context retrieval from vector store
    context = ""
    if store:
        try:
            # Increase search results and improve relevance
            docs = store.similarity_search(query, k=6)
            
            # Organize context by relevance and source diversity
            context_parts = []
            for i, doc in enumerate(docs):
                source = doc.metadata.get('source', 'Unknown')
                content = doc.page_content.strip()
                
                # Add source context for better AI understanding
                if content:
                    if source.startswith('http'):
                        context_parts.append(f"[TCS Website - {source}]\n{content}")
                    elif source.endswith('.pdf'):
                        context_parts.append(f"[TCS Document - {source}]\n{content}")
                    else:
                        context_parts.append(f"[TCS Resource - {source}]\n{content}")
            
            # Join with clear separation
            context = "\n\n---\n\n".join(context_parts)
            
        except Exception as e:
            print(f"Vector search error: {e}")
            context = ""

    # Enhanced hook selection based on query intent
    hook = select_contextual_hook(query)
    
    # Generate response with enhanced prompt
    prompt = build_prompt(context, query, hook)
    response = gemini_reply(prompt)
    
    # Post-process response for better formatting
    response = enhance_response_formatting(response)
    
    # Save messages to session
    session_manager.add_message(username, session_id, "user", query)
    session_manager.add_message(username, session_id, "assistant", response)
    
    # Log to main chat log
    log_chat(username, "user", query)
    log_chat(username, "assistant", response)
    
    return response

def select_contextual_hook(query):
    """Select the most appropriate hook based on query context"""
    query_lower = query.lower()
    
    # Map query themes to appropriate hooks
    if any(word in query_lower for word in ['transform', 'digital', 'modernize', 'innovation']):
        return "With TCS, transformation isn't optional—it's inevitable."
    elif any(word in query_lower for word in ['cloud', 'migration', 'infrastructure']):
        return "Innovation meets impact when TCS is your partner."
    elif any(word in query_lower for word in ['complex', 'challenge', 'problem', 'difficult']):
        return "Turning complexity into clarity—that's the TCS difference."
    elif any(word in query_lower for word in ['solution', 'solve', 'help', 'support']):
        return "TCS doesn't just solve problems, we create possibilities."
    else:
        return "Your vision, accelerated by TCS excellence."

def enhance_response_formatting(response):
    """Post-process AI response for better formatting and structure"""
    # Ensure proper emoji usage for sections
    response = response.replace("**Executive Summary**", "🎯 **Executive Summary**")
    response = response.replace("**Key Insights**", "📋 **Key Insights**")
    response = response.replace("**TCS Solution Approach**", "💼 **TCS Solution Approach**")
    response = response.replace("**Proven Success Stories**", "🏆 **Proven Success Stories**")
    response = response.replace("**Business Impact & ROI**", "📈 **Business Impact & ROI**")
    response = response.replace("**Next Steps & Recommendations**", "🚀 **Next Steps & Recommendations**")
    
    # Ensure proper line breaks after headers
    response = response.replace("###", "\n###")
    response = response.replace("**", "\n**")
    
    # Clean up extra whitespace
    lines = response.split('\n')
    cleaned_lines = []
    for line in lines:
        line = line.strip()
        if line:
            cleaned_lines.append(line)
        elif cleaned_lines and cleaned_lines[-1] != "":
            cleaned_lines.append("")
    
    return '\n'.join(cleaned_lines)