#!/usr/bin/env python3
"""
TCS Automotive Assistant - Core Logic
Advanced chatbot system for automotive industry insights
with user onboarding, document ingestion, data logging, and TCS expertise
"""

import os
import json
import hashlib
import requests
from bs4 import BeautifulSoup
from datetime import datetime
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
import re

warnings.filterwarnings("ignore")
load_dotenv()

# ---------------------- Configuration ----------------------
GEMINI_MODEL_NAME = "gemini-2.0-flash-exp"
LOCAL_EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
DATA_DIR = "data"  # TCS automotive PDFs and documents
LOG_DIR = "logs"
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

# Database files for admin sync
USER_DB_FILE = "user_database.json"
CHAT_LOG_FILE = "chat_logs.jsonl"
SESSIONS_FILE = "user_sessions.json"

def configure_gemini():
    """Configure Gemini AI with API key"""
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("GOOGLE_API_KEY not found in environment variables")
    genai.configure(api_key=api_key)
    return genai.GenerativeModel(GEMINI_MODEL_NAME)

class CustomEmbeddings(Embeddings):
    """Custom embeddings using SentenceTransformer"""
    def __init__(self, model_name: str = LOCAL_EMBED_MODEL):
        self.model = SentenceTransformer(model_name)
    
    def embed_documents(self, texts):
        return [self.model.encode(text).tolist() for text in texts]
    
    def embed_query(self, text):
        return self.model.encode([text])[0].tolist()

class AuthManager:
    """Authentication and user management with admin sync"""
    
    def __init__(self):
        self.user_db_file = USER_DB_FILE
        self.ensure_user_db()
    
    def ensure_user_db(self):
        """Ensure user database exists"""
        if not os.path.exists(self.user_db_file):
            initial_db = {
                "users": {},
                "total_users": 0,
                "created_at": datetime.now().isoformat(),
                "last_updated": datetime.now().isoformat()
            }
            self._save_user_db(initial_db)
    
    def _load_user_db(self):
        """Load user database"""
        try:
            with open(self.user_db_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {"users": {}, "total_users": 0}
    
    def _save_user_db(self, db_data):
        """Save user database"""
        db_data["last_updated"] = datetime.now().isoformat()
        try:
            with open(self.user_db_file, 'w', encoding='utf-8') as f:
                json.dump(db_data, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Error saving user database: {e}")
            return False
    
    def save_user(self, name, email, company, session_id):
        """Save user with proper admin sync"""
        try:
            user_db = self._load_user_db()
            
            # Check if user exists by email
            existing_user_id = None
            for uid, user_data in user_db["users"].items():
                if user_data.get("email", "").lower() == email.lower():
                    existing_user_id = uid
                    break
            
            if existing_user_id:
                # Update existing user
                user_db["users"][existing_user_id].update({
                    "name": name,
                    "company": company,
                    "last_activity": datetime.now().isoformat(),
                    "session_ids": list(set(user_db["users"][existing_user_id].get("session_ids", []) + [session_id]))
                })
                user_id = existing_user_id
            else:
                # Create new user
                user_id = hashlib.md5(f"{email}_{datetime.now().isoformat()}".encode()).hexdigest()
                user_db["users"][user_id] = {
                    "name": name,
                    "email": email.lower(),
                    "company": company,
                    "registered_at": datetime.now().isoformat(),
                    "last_activity": datetime.now().isoformat(),
                    "total_queries": 0,
                    "session_ids": [session_id],
                    "status": "active"
                }
                user_db["total_users"] = len(user_db["users"])
            
            # Save updated database
            if self._save_user_db(user_db):
                print(f"User saved successfully: {name} ({email})")
                return user_id
            else:
                return None
                
        except Exception as e:
            print(f"Error saving user: {e}")
            return None
    
    def get_user_by_session(self, session_id):
        """Get user by session ID"""
        try:
            user_db = self._load_user_db()
            for user_id, user_data in user_db["users"].items():
                if session_id in user_data.get("session_ids", []):
                    return user_data
            return None
        except:
            return None
    
    def update_user_activity(self, session_id):
        """Update user activity and query count"""
        try:
            user_db = self._load_user_db()
            updated = False
            for user_id, user_data in user_db["users"].items():
                if session_id in user_data.get("session_ids", []):
                    user_data["last_activity"] = datetime.now().isoformat()
                    user_data["total_queries"] = user_data.get("total_queries", 0) + 1
                    updated = True
                    break
            
            if updated:
                self._save_user_db(user_db)
                return True
            return False
        except Exception as e:
            print(f"Error updating user activity: {e}")
            return False

class SessionManager:
    """Session management with chat logging"""
    
    def __init__(self):
        self.sessions_file = SESSIONS_FILE
        self.chat_log_file = CHAT_LOG_FILE
        self.ensure_session_files()
    
    def ensure_session_files(self):
        """Ensure session files exist"""
        if not os.path.exists(self.sessions_file):
            with open(self.sessions_file, 'w') as f:
                json.dump({}, f)
        
        if not os.path.exists(self.chat_log_file):
            with open(self.chat_log_file, 'w') as f:
                pass
    
    def log_chat_interaction(self, session_id, query, response, sources=None, user_id=None):
        """Log chat interaction for admin panel"""
        try:
            log_entry = {
                "timestamp": datetime.now().isoformat(),
                "session_id": session_id,
                "user_id": user_id,
                "query": query,
                "response": response,
                "sources": sources or [],
                "query_length": len(query.split()),
                "response_length": len(response.split()),
                "source_count": len(sources) if sources else 0
            }
            
            with open(self.chat_log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
            
            return True
        except Exception as e:
            print(f"Error logging chat: {e}")
            return False

# Global instances
auth_manager = AuthManager()
session_manager = SessionManager()

def get_embedding_model():
    """Get embedding model"""
    return CustomEmbeddings()

def read_pdf_file(file_path):
    """Extract text from PDF"""
    try:
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text.strip()
    except Exception as e:
        print(f"Error reading PDF {file_path}: {e}")
        return ""

def read_docx_file(file_path):
    """Extract text from DOCX"""
    try:
        doc = docx.Document(file_path)
        text = ""
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        return text.strip()
    except Exception as e:
        print(f"Error reading DOCX {file_path}: {e}")
        return ""

def read_txt_file(file_path):
    """Read text file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read().strip()
    except Exception as e:
        print(f"Error reading TXT {file_path}: {e}")
        return ""

def scrape_tcs_automotive_content():
    """Scrape TCS automotive website content"""
    tcs_urls = [
        "https://www.tcs.com/what-we-do/industries/automotive",
        "https://www.tcs.com/insights/automotive",
    ]
    
    scraped_content = []
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    for url in tcs_urls:
        try:
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                for script in soup(["script", "style"]):
                    script.decompose()
                
                text = soup.get_text()
                lines = (line.strip() for line in text.splitlines())
                chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
                text = ' '.join(chunk for chunk in chunks if chunk)
                
                if len(text) > 500:
                    doc = Document(
                        page_content=text[:5000],
                        metadata={
                            "source": url,
                            "type": "web_scrape",
                            "scraped_at": datetime.now().isoformat(),
                            "title": soup.title.string if soup.title else "TCS Automotive Content"
                        }
                    )
                    scraped_content.append(doc)
                    
        except Exception as e:
            print(f"Error scraping {url}: {e}")
            continue
    
    return scraped_content

def load_documents():
    """Load documents from data directory and web"""
    documents = []
    
    if os.path.exists(DATA_DIR):
        for filename in os.listdir(DATA_DIR):
            file_path = os.path.join(DATA_DIR, filename)
            
            if filename.lower().endswith('.pdf'):
                content = read_pdf_file(file_path)
            elif filename.lower().endswith('.docx'):
                content = read_docx_file(file_path)
            elif filename.lower().endswith('.txt'):
                content = read_txt_file(file_path)
            else:
                continue
            
            if content:
                doc = Document(
                    page_content=content,
                    metadata={
                        "source": filename,
                        "type": "pdf" if filename.endswith('.pdf') else "docx" if filename.endswith('.docx') else "txt",
                        "loaded_at": datetime.now().isoformat()
                    }
                )
                documents.append(doc)
    
    web_docs = scrape_tcs_automotive_content()
    documents.extend(web_docs)
    
    return documents

def build_vectorstore(extra_docs=None):
    """Build FAISS vectorstore"""
    try:
        documents = load_documents()
        
        if extra_docs:
            documents.extend(extra_docs)
        
        if not documents:
            print("No documents found")
            return None
        
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
        )
        
        texts = text_splitter.split_documents(documents)
        embeddings = get_embedding_model()
        vectorstore = FAISS.from_documents(texts, embeddings)
        vectorstore.save_local("tcs_automotive_vectorstore")
        
        print(f"Built vectorstore with {len(texts)} chunks")
        return vectorstore
        
    except Exception as e:
        print(f"Error building vectorstore: {e}")
        return None

def load_vectorstore():
    """Load existing vectorstore"""
    try:
        embeddings = get_embedding_model()
        vectorstore = FAISS.load_local("tcs_automotive_vectorstore", embeddings, allow_dangerous_deserialization=True)
        return vectorstore
    except Exception as e:
        print(f"Error loading vectorstore: {e}")
        return build_vectorstore()

def tcs_automotive_reply(context, query, hook=None):
    """Smart TCS automotive response - adapts to user's question style"""
    ctx = context[:4000] if context else ""
    
    if hook is None:
        hook = "Ready to accelerate your automotive innovation journey with TCS? Let's discuss your next breakthrough!"
    
    # Analyze user's question to understand their intent
    query_lower = query.lower()
    
    # Check for specific number requests (5 points, 3 ways, etc.)
    number_patterns = [
        r'(\d+)\s*(?:bullet\s*)?points?',
        r'(\d+)\s*(?:ways?|methods?|strategies?|steps?|reasons?|benefits?|advantages?)',
        r'(?:give|tell|list)\s*(?:me\s*)?(\d+)',
        r'in\s*(\d+)\s*(?:points?|ways?|steps?)',
        r'top\s*(\d+)'
    ]
    
    requested_number = None
    for pattern in number_patterns:
        match = re.search(pattern, query_lower)
        if match:
            requested_number = int(match.group(1))
            break
    
    # Check for brevity indicators
    is_brief = any(word in query_lower for word in [
        'short', 'brief', 'quickly', 'summary', 'simple', 'concise'
    ])
    
    # Check for detailed requests
    is_detailed = any(word in query_lower for word in [
        'detailed', 'comprehensive', 'thorough', 'complete', 'elaborate', 'explain everything'
    ])
    
    # Smart response based on user's request
    if requested_number:
        # User asked for specific number of points
        return f"""
You are the TCS Automotive Business Transformation Consultant.

KNOWLEDGE CONTEXT: {ctx}

CLIENT QUESTION: {query}

The user specifically asked for {requested_number} points. Provide EXACTLY {requested_number} bullet points:

• [Point 1 - valuable TCS automotive insight]
• [Point 2 - practical business value]
• [Point 3 - implementation strategy]
{f"• [Point 4 - technology advantage]" if requested_number >= 4 else ""}
{f"• [Point 5 - competitive edge]" if requested_number >= 5 else ""}
{f"• [Point 6 - future opportunity]" if requested_number >= 6 else ""}

Each point should be concise, actionable, and demonstrate TCS automotive expertise.

End with: {hook}
"""
    
    elif is_brief:
        # User wants short answer
        return f"""
You are the TCS Automotive Business Transformation Consultant.

KNOWLEDGE CONTEXT: {ctx}

CLIENT QUESTION: {query}

The user wants a BRIEF response. Keep it short and direct:

• Provide 2-3 key points maximum
• Focus on essential TCS automotive value
• Be concise but informative
• No lengthy explanations

End with: {hook}
"""
    
    elif is_detailed:
        # User wants comprehensive answer
        return f"""
You are the TCS Automotive Business Transformation Consultant with the years of experience.

KNOWLEDGE CONTEXT: {ctx}

CLIENT QUESTION: {query}

The user wants a DETAILED response. Provide comprehensive coverage:

### Executive Summary
- Detailed answer demonstrating TCS automotive value

### Key Insights
• Comprehensive insight 1: [Detailed TCS automotive explanation]
• Comprehensive insight 2: [Detailed business impact]
• Comprehensive insight 3: [Detailed implementation approach]

### TCS Solutions Approach
- Assessment: How TCS evaluates the challenge
- Implementation: Proven TCS methodology
- Value Delivery: Expected outcomes and benefits

### Business Impact & ROI
• Operational improvements and efficiency gains
• Cost optimization and financial benefits
• Innovation acceleration and competitive advantages

### Next Steps
1. Immediate actions and quick wins
2. Strategic planning and long-term approach
3. TCS partnership and ongoing support

End with: {hook}
"""
    
    else:
        # Default balanced response
        return f"""
You are the TCS Automotive Business Transformation Consultant.

KNOWLEDGE CONTEXT: {ctx}

CLIENT QUESTION: {query}

Provide a professional, balanced response:

Give a direct answer to their question with 3-4 key insights that demonstrate TCS automotive expertise. Focus on practical value and business impact.

Format your response naturally based on the question - use bullet points only if listing multiple items, otherwise use flowing paragraphs.

End with: {hook}
"""

def process_chat_message(query, session_id, vectorstore):
    """Process chat with admin logging"""
    try:
        # Get user info for admin logging
        user_data = auth_manager.get_user_by_session(session_id)
        user_id = None
        
        if user_data:
            # Find user_id
            user_db = auth_manager._load_user_db()
            for uid, data in user_db["users"].items():
                if session_id in data.get("session_ids", []):
                    user_id = uid
                    break
        
        # Update user activity
        auth_manager.update_user_activity(session_id)
        
        # Get context from vectorstore
        context = ""
        sources = []
        
        if vectorstore:
            try:
                docs = vectorstore.similarity_search_with_score(query, k=4)
                
                context_parts = []
                for doc, score in docs:
                    context_parts.append(doc.page_content)
                    sources.append({
                        "content": doc.page_content[:200] + "...",
                        "metadata": doc.metadata,
                        "score": float(score) if score else 0.8
                    })
                
                context = "\n\n".join(context_parts[:3])
                
            except Exception as e:
                print(f"Error in similarity search: {e}")
        
        # Generate smart response
        prompt = tcs_automotive_reply(context, query)
        model = configure_gemini()
        response = model.generate_content(prompt)
        response_text = response.text if response else "I apologize, but I'm unable to process your request at the moment."
        
        # Log interaction for admin panel
        session_manager.log_chat_interaction(
            session_id=session_id,
            user_id=user_id,
            query=query,
            response=response_text,
            sources=sources
        )
        
        return {
            "response": response_text,
            "sources": sources,
            "context_used": bool(context),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"Error processing chat: {e}")
        error_response = "I apologize, but I'm experiencing technical difficulties. Please try rephrasing your question."
        
        # Log error
        if 'user_id' in locals():
            session_manager.log_chat_interaction(
                session_id=session_id,
                user_id=user_id,
                query=query,
                response=error_response,
                sources=[]
            )
        
        return {
            "response": error_response,
            "sources": [],
            "context_used": False,
            "error": str(e)
        }

def get_chat_analytics():
    """Get analytics for admin dashboard"""
    try:
        user_db = auth_manager._load_user_db()
        total_users = len(user_db.get("users", {}))
        
        total_chats = 0
        if os.path.exists(CHAT_LOG_FILE):
            with open(CHAT_LOG_FILE, 'r') as f:
                total_chats = sum(1 for line in f)
        
        active_users = len([u for u in user_db.get("users", {}).values() if u.get("total_queries", 0) > 0])
        
        return {
            "total_users": total_users,
            "total_chats": total_chats,
            "active_users": active_users,
            "last_updated": datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"Error getting analytics: {e}")
        return {
            "total_users": 0,
            "total_chats": 0,
            "active_users": 0,
            "error": str(e)
        }
