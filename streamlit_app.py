#!/usr/bin/env python3
"""
TCS Marketing Hook AI - Streamlit Version
Complete chatbot application using Streamlit
"""

from PyPDF2 import PdfReader
import docx
import streamlit as st
import json
import os
from datetime import datetime
import time

# Import our existing logic
from chatbot_logic import (
    AuthManager, SessionManager, get_embedding_model, 
    build_vectorstore, process_chat_message
)


# Configure Streamlit page
st.set_page_config(
    page_title="TCS Marketing Hook AI",
    page_icon="💡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for modern UI
st.markdown("""
<style>
/* Import Google Fonts */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* Global Styles */
.main {
    font-family: 'Inter', sans-serif;
}

/* Dark theme variables */
:root {
    --primary-bg: linear-gradient(135deg, #0f0f23 0%, #1a1a2e 50%, #16213e 100%);
    --secondary-bg: rgba(255, 255, 255, 0.05);
    --accent-blue: #3b82f6;
    --accent-green: #10b981;
    --text-primary: #ffffff;
    --text-secondary: #94a3b8;
    --border-color: rgba(255, 255, 255, 0.1);
    --glass-bg: rgba(255, 255, 255, 0.1);
}

/* Main container */
.stApp {
    background: linear-gradient(135deg, #0f0f23 0%, #1a1a2e 50%, #16213e 100%);
    color: white;
}

/* Header styling */
.main-header {
    text-align: center;
    padding: 2rem 0;
    background: linear-gradient(135deg, rgba(59, 130, 246, 0.1), rgba(16, 185, 129, 0.1));
    border-radius: 15px;
    margin-bottom: 2rem;
    border: 1px solid rgba(255, 255, 255, 0.1);
    backdrop-filter: blur(20px);
}

.main-title {
    font-size: 2.5rem;
    font-weight: 700;
    background: linear-gradient(45deg, #3b82f6, #10b981);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.5rem;
}

.main-subtitle {
    font-size: 1.1rem;
    color: #94a3b8;
    margin-bottom: 0;
}

/* Auth container */
.auth-container {
    max-width: 400px;
    margin: 0 auto;
    padding: 2rem;
    background: rgba(255, 255, 255, 0.05);
    border-radius: 20px;
    border: 1px solid rgba(255, 255, 255, 0.1);
    backdrop-filter: blur(20px);
}

/* Modern Chat Message Styling */
.chat-message {
    display: flex;
    margin: 1.5rem 0;
    animation: slideInMessage 0.4s ease-out;
}

@keyframes slideInMessage {
    from {
        opacity: 0;
        transform: translateY(20px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

.message-avatar {
    width: 45px;
    height: 45px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.4rem;
    margin-right: 1rem;
    flex-shrink: 0;
    border: 2px solid rgba(255, 255, 255, 0.1);
    box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
}

.user-avatar {
    background: linear-gradient(135deg, #3b82f6, #1d4ed8);
}

.assistant-avatar {
    background: linear-gradient(135deg, #10b981, #059669);
}

.message-content {
    flex: 1;
    max-width: calc(100% - 60px);
}

.message-bubble {
    background: rgba(255, 255, 255, 0.08);
    backdrop-filter: blur(20px);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 18px;
    padding: 1.2rem 1.5rem;
    position: relative;
    word-wrap: break-word;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
}

.user-message .message-bubble {
    background: linear-gradient(135deg, rgba(59, 130, 246, 0.2), rgba(29, 78, 216, 0.08));
    border-color: rgba(59, 130, 246, 0.4);
    margin-left: 25%;
}

.assistant-message .message-bubble {
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.2), rgba(5, 150, 105, 0.08));
    border-color: rgba(16, 185, 129, 0.4);
    margin-right: 15%;
}

.message-text {
    color: #ffffff;
    line-height: 1.6;
    font-size: 1rem;
    margin: 0;
}

.message-meta {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-top: 0.8rem;
    padding-top: 0.8rem;
    border-top: 1px solid rgba(255, 255, 255, 0.1);
}

.message-time {
    font-size: 0.75rem;
    color: #94a3b8;
    font-weight: 500;
}

.message-actions {
    display: flex;
    gap: 0.5rem;
}

.message-action-btn {
    background: rgba(255, 255, 255, 0.1);
    border: 1px solid rgba(255, 255, 255, 0.2);
    border-radius: 6px;
    padding: 0.25rem 0.5rem;
    color: #94a3b8;
    font-size: 0.7rem;
    cursor: pointer;
    transition: all 0.2s ease;
}

.message-action-btn:hover {
    background: rgba(255, 255, 255, 0.2);
    color: #ffffff;
}

/* Enhanced content formatting */
.assistant-message .message-text h3 {
    color: #10b981;
    font-size: 1.1rem;
    margin: 0 0 0.8rem 0;
    font-weight: 600;
}

.assistant-message .message-text h4 {
    color: #3b82f6;
    font-size: 1rem;
    margin: 1rem 0 0.5rem 0;
    font-weight: 600;
}

.assistant-message .message-text ul {
    margin: 0.8rem 0;
    padding-left: 1.2rem;
}

.assistant-message .message-text li {
    color: #e2e8f0;
    margin-bottom: 0.4rem;
    line-height: 1.5;
}

.assistant-message .message-text strong {
    color: #60a5fa;
    font-weight: 600;
}

.assistant-message .message-text p {
    margin: 0.8rem 0;
    color: #e2e8f0;
}

/* Typing indicator */
.typing-indicator {
    display: flex;
    align-items: center;
    margin: 1.5rem 0;
    animation: slideInMessage 0.4s ease-out;
}

.typing-avatar {
    width: 45px;
    height: 45px;
    border-radius: 50%;
    background: linear-gradient(135deg, #10b981, #059669);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.4rem;
    margin-right: 1rem;
    border: 2px solid rgba(255, 255, 255, 0.1);
}

.typing-bubble {
    background: rgba(16, 185, 129, 0.1);
    border: 1px solid rgba(16, 185, 129, 0.3);
    border-radius: 18px;
    padding: 1rem 1.5rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
}

.typing-dots {
    display: flex;
    gap: 0.3rem;
}

.typing-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #10b981;
    animation: typingPulse 1.4s infinite ease-in-out;
}

.typing-dot:nth-child(1) { animation-delay: -0.32s; }
.typing-dot:nth-child(2) { animation-delay: -0.16s; }
.typing-dot:nth-child(3) { animation-delay: 0s; }

@keyframes typingPulse {
    0%, 80%, 100% {
        transform: scale(0.8);
        opacity: 0.5;
    }
    40% {
        transform: scale(1);
        opacity: 1;
    }
}

.typing-text {
    color: #10b981;
    font-style: italic;
    font-size: 0.9rem;
}

/* Sidebar styling */
.css-1d391kg {
    background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%);
}

/* Button styling */
.stButton > button {
    background: linear-gradient(45deg, #3b82f6, #1d4ed8);
    color: white;
    border: none;
    border-radius: 10px;
    padding: 0.5rem 1rem;
    font-weight: 600;
    transition: all 0.3s ease;
    border: 1px solid rgba(255, 255, 255, 0.1);
}

.stButton > button:hover {
    background: linear-gradient(45deg, #1d4ed8, #3b82f6);
    transform: translateY(-2px);
    box-shadow: 0 10px 25px rgba(59, 130, 246, 0.3);
}

/* Input styling */
.stTextInput > div > div > input {
    background: rgba(255, 255, 255, 0.1);
    border: 2px solid rgba(255, 255, 255, 0.1);
    border-radius: 10px;
    color: white;
    backdrop-filter: blur(10px);
}

.stTextInput > div > div > input:focus {
    border-color: #3b82f6;
    box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.3);
}

.stTextArea > div > div > textarea {
    background: rgba(255, 255, 255, 0.1);
    border: 2px solid rgba(255, 255, 255, 0.1);
    border-radius: 10px;
    color: white;
    backdrop-filter: blur(10px);
}

.stTextArea > div > div > textarea:focus {
    border-color: #3b82f6;
    box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.3);
}

/* Selectbox styling */
.stSelectbox > div > div > select {
    background: rgba(255, 255, 255, 0.1);
    border: 2px solid rgba(255, 255, 255, 0.1);
    border-radius: 10px;
    color: white;
}

/* Session item styling */
.session-item {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 10px;
    padding: 0.8rem;
    margin: 0.5rem 0;
    cursor: pointer;
    transition: all 0.3s ease;
}

.session-item:hover {
    background: rgba(255, 255, 255, 0.1);
    transform: translateX(5px);
}

.session-item.active {
    background: rgba(59, 130, 246, 0.2);
    border-color: rgba(59, 130, 246, 0.5);
}

/* Welcome screen */
.welcome-container {
    text-align: center;
    padding: 3rem 1rem;
    background: rgba(255, 255, 255, 0.02);
    border-radius: 15px;
    border: 1px solid rgba(255, 255, 255, 0.1);
    margin: 2rem 0;
}

.welcome-title {
    font-size: 2rem;
    margin-bottom: 1rem;
    color: white;
}

.welcome-text {
    font-size: 1.1rem;
    color: #94a3b8;
    margin-bottom: 2rem;
    line-height: 1.6;
}

.sample-question {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 10px;
    padding: 1rem;
    margin: 0.5rem;
    cursor: pointer;
    transition: all 0.3s ease;
    font-style: italic;
    color: #94a3b8;
}

.sample-question:hover {
    background: rgba(255, 255, 255, 0.1);
    border-color: #3b82f6;
    transform: translateY(-2px);
}

/* Success/Error messages */
.success-message {
    background: rgba(16, 185, 129, 0.2);
    border: 1px solid rgba(16, 185, 129, 0.3);
    color: #10b981;
    padding: 0.8rem;
    border-radius: 10px;
    margin: 1rem 0;
}

.error-message {
    background: rgba(239, 68, 68, 0.2);
    border: 1px solid rgba(239, 68, 68, 0.3);
    color: #ef4444;
    padding: 0.8rem;
    border-radius: 10px;
    margin: 1rem 0;
}

/* Hide Streamlit elements */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header {visibility: hidden;}
.stDeployButton {display:none;}

/* Typography */
h1, h2, h3, h4, h5, h6 {
    color: white;
    font-weight: 600;
}

p {
    color: #94a3b8;
    line-height: 1.6;
}

/* Loading animation */
.loading-spinner {
    border: 3px solid rgba(59, 130, 246, 0.3);
    border-radius: 50%;
    border-top: 3px solid #3b82f6;
    width: 30px;
    height: 30px;
    animation: spin 1s linear infinite;
    margin: 1rem auto;
}

@keyframes spin {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
}
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'auth_manager' not in st.session_state:
    st.session_state.auth_manager = AuthManager()

if 'session_manager' not in st.session_state:
    st.session_state.session_manager = SessionManager()

if 'embedding_model' not in st.session_state:
    st.session_state.embedding_model = get_embedding_model()

if 'vector_store' not in st.session_state:
    with st.spinner("🔄 Loading AI knowledge base..."):
        st.session_state.vector_store = build_vectorstore(st.session_state.embedding_model)

if 'user' not in st.session_state:
    st.session_state.user = None

if 'current_session' not in st.session_state:
    st.session_state.current_session = None

if 'sessions' not in st.session_state:
    st.session_state.sessions = {}

if 'messages' not in st.session_state:
    st.session_state.messages = []

# Helper functions
def show_message(message, type="info"):
    """Show success/error messages"""
    if type == "success":
        st.markdown(f'<div class="success-message">✅ {message}</div>', unsafe_allow_html=True)
    elif type == "error":
        st.markdown(f'<div class="error-message">❌ {message}</div>', unsafe_allow_html=True)
    else:
        st.info(message)

def format_ai_response(content):
    """Format AI response with proper structure for professional display"""
    import re
    
    # Remove markdown asterisks from headers and content
    content = re.sub(r'\*\*(.*?)\*\*', r'\1', content)
    
    # Clean up header formatting - remove ### and make them proper headers
    content = re.sub(r'^### 🎯 Executive Summary', r'## Executive Summary', content, flags=re.MULTILINE)
    content = re.sub(r'^### 📋 Key Insights', r'## Key Insights', content, flags=re.MULTILINE)
    content = re.sub(r'^### 💼 TCS Solution Approach', r'## TCS Solution Approach', content, flags=re.MULTILINE)
    content = re.sub(r'^### 🏆 (.*)', r'## \1', content, flags=re.MULTILINE)
    content = re.sub(r'^### 📈 (.*)', r'## \1', content, flags=re.MULTILINE)
    content = re.sub(r'^### 🚀 (.*)', r'## \1', content, flags=re.MULTILINE)
    
    # Remove any remaining ### headers
    content = re.sub(r'^### (.*?)$', r'## \1', content, flags=re.MULTILINE)
    
    # Clean up bullet points - ensure proper formatting
    content = re.sub(r'^• ', r'- ', content, flags=re.MULTILINE)
    
    # Add proper spacing around sections
    content = re.sub(r'^## ', r'\n## ', content, flags=re.MULTILINE)
    
    return content.strip()

def process_uploaded_file(uploaded_file):
    """Process uploaded file and add to session state for context"""
    import tempfile
    import os
    from PyPDF2 import PdfReader
    import docx
    
    try:
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=f"_{uploaded_file.name}") as tmp_file:
            tmp_file.write(uploaded_file.getvalue())
            tmp_path = tmp_file.name
        
        # Extract text based on file type
        text_content = ""
        file_extension = uploaded_file.name.lower().split('.')[-1]
        
        if file_extension == 'pdf':
            text_content = extract_pdf_text(tmp_path)
        elif file_extension in ['docx', 'doc']:
            text_content = extract_docx_text(tmp_path)
        elif file_extension == 'txt':
            with open(tmp_path, 'r', encoding='utf-8', errors='ignore') as f:
                text_content = f.read()
        
        # Store in session state for use in chat
        if 'uploaded_docs' not in st.session_state:
            st.session_state.uploaded_docs = {}
        
        st.session_state.uploaded_docs[uploaded_file.name] = {
            'content': text_content[:5000],  # Limit content size
            'type': file_extension,
            'size': uploaded_file.size
        }
        
        # Clean up temporary file
        os.unlink(tmp_path)
        
        return text_content
        
    except Exception as e:
        st.error(f"Error processing {uploaded_file.name}: {str(e)}")
        return ""

def extract_pdf_text(file_path):
    """Extract text from PDF file"""
    try:
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text.strip()
    except Exception as e:
        return f"Error reading PDF: {str(e)}"


def extract_docx_text(file_path):
    """Extract text from Word document"""
    try:
        doc = docx.Document(file_path)
        text = ""
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        return text.strip()
    except Exception as e:
        return f"Error reading Word document: {str(e)}"

def format_timestamp(timestamp):
    """Format timestamp for display"""
    date = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
    now = datetime.now()
    diff = now - date.replace(tzinfo=None)
    
    if diff.days == 0:
        return date.strftime("%H:%M")
    elif diff.days < 7:
        return date.strftime("%a")
    else:
        return date.strftime("%m/%d")

def load_user_sessions():
    """Load sessions for current user"""
    if st.session_state.user:
        st.session_state.sessions = st.session_state.session_manager.get_user_sessions(st.session_state.user)

def create_new_session():
    """Create a new chat session"""
    if st.session_state.user:
        session_id = st.session_state.session_manager.create_session(st.session_state.user)
        st.session_state.current_session = session_id
        st.session_state.messages = []
        load_user_sessions()
        return session_id
    return None

def load_session(session_id):
    """Load messages from a specific session"""
    if st.session_state.user:
        messages = st.session_state.session_manager.get_session_messages(st.session_state.user, session_id)
        st.session_state.messages = messages
        st.session_state.current_session = session_id
        st.rerun()

def delete_session(session_id):
    """Delete a session"""
    if st.session_state.user:
        success = st.session_state.session_manager.delete_session(st.session_state.user, session_id)
        if success:
            if st.session_state.current_session == session_id:
                st.session_state.current_session = None
                st.session_state.messages = []
            load_user_sessions()
            show_message("Session deleted successfully", "success")
            st.rerun()

def send_message(user_message):
    """Send a message and get AI response using Streamlit chat components"""
    # Ensure session exists before processing
    if not st.session_state.current_session:
        create_new_session()
        # Give time for session to be created
        if not st.session_state.current_session:
            st.error("Failed to create session. Please try again.")
            return

    # Display user message immediately
    with st.chat_message("user"):
        st.markdown(user_message)

    # Show AI thinking with spinner
    with st.chat_message("assistant"):
        with st.spinner("🤖 TCS AI is Thinking!!!..."):
            # Enhanced message processing with document context
            response = process_chat_message_with_docs(
                user_message,
                st.session_state.vector_store,
                st.session_state.user,
                st.session_state.current_session,
                st.session_state.session_manager
            )

        # Format response for better display
        formatted_response = format_response_for_display(response)

        # Display AI response
        st.markdown(formatted_response)

    # Reload messages for persistence
    messages = st.session_state.session_manager.get_session_messages(
        st.session_state.user,
        st.session_state.current_session
    )
    st.session_state.messages = messages
    load_user_sessions()

def process_chat_message_with_docs(query, store, username, session_id, session_manager):
    """Smart chat processing that adapts response style based on query type"""
    from chatbot_logic import gemini_reply, select_contextual_hook, log_chat
    
    # Detect if this is a business problem or casual question
    is_business_problem = detect_business_problem(query)
    
    # Get context from vector store when needed
    context = ""
    if store and (is_business_problem or any(word in query.lower() for word in ['tcs', 'service', 'solution', 'case study'])):
        try:
            docs = store.similarity_search(query, k=4)
            context_parts = []
            for doc in docs:
                source = doc.metadata.get('source', 'Unknown')
                content = doc.page_content.strip()
                if content:
                    context_parts.append(content)
            context = "\n\n".join(context_parts[:3])  # Limit context
        except Exception as e:
            print(f"Vector search error: {e}")
            context = ""
    
    # Add uploaded documents context if available
    uploaded_context = ""
    if hasattr(st.session_state, 'uploaded_docs') and st.session_state.uploaded_docs:
        uploaded_parts = []
        for filename, doc_data in st.session_state.uploaded_docs.items():
            content = doc_data['content'][:1000]  # Limit content
            uploaded_parts.append(f"Document {filename}: {content}")
        uploaded_context = "\n\n".join(uploaded_parts)
    
    # Choose prompt based on query type
    if is_business_problem or uploaded_context:
        prompt = build_business_problem_prompt(context, uploaded_context, query)
    else:
        prompt = build_casual_chat_prompt(context, query)
    
    # Generate response
    response = gemini_reply(prompt)
    
    # Clean response formatting
    response = clean_response_formatting(response)
    
    # Save messages
    session_manager.add_message(username, session_id, "user", query)
    session_manager.add_message(username, session_id, "assistant", response)
    
    # Log
    log_chat(username, "user", query)
    log_chat(username, "assistant", response)
    
    return response

def detect_business_problem(query):
    """Detect if the user is describing a business problem or challenge"""
    problem_keywords = [
        'problem', 'issue', 'challenge', 'difficulty', 'struggle', 'trouble',
        'inefficient', 'slow', 'expensive', 'outdated', 'legacy', 'manual',
        'need help', 'need solution', 'how to improve', 'optimize', 'transform',
        'modernize', 'upgrade', 'migrate', 'implement', 'facing', 'dealing with'
    ]
    
    query_lower = query.lower()
    return any(keyword in query_lower for keyword in problem_keywords)

def build_business_problem_prompt(context, uploaded_context, query):
    """Build prompt for business problem analysis"""
    full_context = ""
    if context:
        full_context += f"TCS Knowledge Base:\n{context}\n\n"
    if uploaded_context:
        full_context += f"User Documents:\n{uploaded_context}\n\n"
    
    return f"""
You are a TCS Business Consultant with 20+ years of experience helping companies solve business challenges.

Context Information:
{full_context}

User's Question/Problem: {query}

Please provide a helpful, professional response that:
1. Acknowledges their specific situation
2. Provides practical insights and recommendations using bullet points for clarity
3. Explains how TCS can help solve their problem
4. Keeps the response concise but informative (2-3 paragraphs + bullet points)
5. Uses bullet points (•) for key insights, benefits, or recommendations
6. Uses clean, readable formatting without ** symbols - no bold text formatting
7. Use plain text for all titles and headings

IMPORTANT FORMATTING RULES:
- Put each bullet point on a separate line with an empty line between them
- Use this exact format for bullet points:

• First point here

• Second point here

• Third point here

- Do NOT put multiple bullet points on the same line
- Always start bullet points with • followed by a space
- Put an empty line after each bullet point to ensure proper separation

Format your response with:
- Opening paragraph acknowledging the situation
- Bullet points for key insights or recommendations (each on separate lines)
- Closing paragraph explaining TCS value

Focus on being helpful and solution-oriented. Use the context information when relevant.
"""

def build_casual_chat_prompt(context, query):
    """Build prompt for casual conversation"""
    context_info = f"\n\nTCS Information:\n{context}" if context else ""
    
    return f"""
You are a friendly TCS representative who can answer questions about TCS services, capabilities, and solutions.

User asked: {query}{context_info}

Please provide a helpful, conversational response that:
1. Answers their question directly
2. Is friendly and professional
3. Keeps it concise (1-2 paragraphs)
4. Uses bullet points (•) when listing features, benefits, or key points
5. Uses clean formatting without ** symbols - no bold text formatting
6. Use plain text for all titles and headings
7. Includes relevant TCS information when appropriate

IMPORTANT FORMATTING RULES:
- Put each bullet point on a separate line with an empty line between them
- Use this exact format for bullet points:

• First point here

• Second point here

• Third point here

- Do NOT put multiple bullet points on the same line
- Always start bullet points with • followed by a space
- Put an empty line after each bullet point to ensure proper separation

Use bullet points to make information easy to read and understand.
Be natural and helpful in your response.
"""

def format_response_for_display(response):
    """Format AI response for proper display in Streamlit with correct bullet points"""
    import re

    # Clean up the response first
    response = response.strip()

    # First, handle bullet points that are all on one line (separated by spaces)
    # Look for patterns like "• text • text • text"
    response = re.sub(r'• ([^•]+?)(?=\s+•|\s*$)', r'• \1\n', response)

    # Fix any remaining bullet point formatting
    response = re.sub(r'^[•\-\*]\s*', '• ', response, flags=re.MULTILINE)

    # Split into lines and process each line
    lines = response.split('\n')
    formatted_lines = []

    for line in lines:
        line = line.strip()
        if not line:
            # Keep empty lines for spacing
            formatted_lines.append('')
        elif line.startswith('•'):
            # This is a bullet point - ensure it's on its own line
            formatted_lines.append(line)
        else:
            # Regular text
            formatted_lines.append(line)

    # Join lines back together
    response = '\n'.join(formatted_lines)

    # Clean up multiple consecutive empty lines
    response = re.sub(r'\n\s*\n\s*\n+', '\n\n', response)

    # Ensure proper spacing around sections and headers
    response = re.sub(r'(#{1,3}\s+.*?)\n([^#\n])', r'\1\n\n\2', response)

    # Final cleanup - ensure bullet points are properly separated
    response = re.sub(r'(•[^\n]+)\s+(•[^\n]+)', r'\1\n\2', response)

    return response.strip()

def clean_response_formatting(response):
    """Clean up response formatting but keep bullet points"""
    import re

    # Remove ** symbols
    response = re.sub(r'\*\*(.*?)\*\*', r'\1', response)

    # Clean up excessive headers
    response = re.sub(r'^#{1,6}\s*', '', response, flags=re.MULTILINE)

    # Ensure proper bullet points formatting
    response = re.sub(r'^[•\-\*]\s*', '• ', response, flags=re.MULTILINE)

    # Clean up extra whitespace but preserve structure
    response = re.sub(r'\n\s*\n', '\n\n', response)

    return response.strip()

def build_enhanced_prompt(context, query, hook):
    """Build enhanced prompt that handles both TCS knowledge and user documents"""
    ctx = context[:6000] if context else ""
    
    return f"""
You are the **TCS AI Business Transformation Consultant** - an expert advisor with 20+ years of experience helping enterprises achieve digital excellence through TCS solutions.

**KNOWLEDGE BASE & DOCUMENT CONTEXT:**
{ctx}

**CLIENT INQUIRY:** {query}

**YOUR ENHANCED CAPABILITIES:**
🎯 **Role:** Senior Digital Transformation Consultant at TCS
📊 **Experience:** 20+ years in enterprise solutions, digital transformation, and business consulting
🏆 **Specialization:** TCS services, case studies, success stories, document analysis, and proven methodologies
📋 **Document Analysis:** Expert in analyzing business documents, presentations, and reports

**RESPONSE INSTRUCTIONS:**

1. **If user uploaded documents are present:**
   - Analyze the uploaded documents thoroughly
   - Identify key business challenges, opportunities, or requirements from the documents
   - Provide specific insights based on the document content
   - Recommend relevant TCS solutions that address the specific needs identified in the documents
   - Reference specific parts of the uploaded documents in your analysis

2. **For general TCS questions:**
   - Use the TCS knowledge base to provide comprehensive answers
   - Include case studies and success stories where relevant
   - Provide structured responses with clear business value

3. **For mixed queries (documents + TCS questions):**
   - Integrate insights from both uploaded documents and TCS knowledge base
   - Show how TCS solutions can specifically address the challenges/opportunities in the user's documents

**RESPONSE STRUCTURE - Follow this format:**

## Executive Summary

Provide a comprehensive 3-4 sentence executive overview that addresses the client's question and demonstrates deep understanding of their business context. This should position TCS as the strategic partner who understands both the challenges and opportunities, while highlighting the transformational value TCS brings to their specific situation.

## Key Insights and Strategic Analysis

**Business Context Analysis:**
Conduct a thorough analysis of the current business landscape, identifying critical pain points, market pressures, and competitive dynamics that are driving the need for transformation. Examine how emerging technologies, regulatory changes, and customer expectations are reshaping the industry.

**Document Analysis:** [When documents are uploaded]
Provide detailed analysis of the uploaded business documents, identifying key themes, strategic priorities, financial implications, and operational challenges. Extract specific data points, metrics, and business objectives mentioned in the documents.

**TCS Strategic Alignment:**
Demonstrate how TCS's global expertise, proven methodologies, and industry-specific solutions directly address the identified challenges and align with the client's strategic objectives.

## TCS Solution Architecture and Approach

**Assessment and Discovery Phase:**
Detail TCS's comprehensive assessment methodology, including stakeholder interviews, current state analysis, technology audits, and business process evaluation. Explain how TCS conducts gap analysis and develops transformation roadmaps tailored to the client's specific context.

**Implementation Strategy:**
Outline TCS's proven implementation approach, including agile methodologies, change management frameworks, risk mitigation strategies, and quality assurance processes. Describe how TCS ensures minimal business disruption while maximizing transformation impact.

**Technology Integration:**
Explain how TCS leverages cutting-edge technologies including AI/ML, cloud platforms, automation tools, and data analytics to create comprehensive solutions that drive business value and competitive advantage.

**Value Delivery Framework:**
Detail TCS's approach to measuring and delivering value, including KPI frameworks, success metrics, and continuous improvement processes that ensure sustained business impact.

## Industry Success Stories and Case Studies

Present relevant TCS success stories that mirror the client's situation, including specific industry examples, transformation challenges overcome, technologies implemented, and quantifiable business outcomes achieved. Include details about client partnerships, implementation timelines, and lessons learned.

## Business Impact and Return on Investment

**Quantifiable Benefits:**
- Efficiency improvements with specific percentage gains in productivity and operational performance
- Cost optimization opportunities including infrastructure savings, process automation benefits, and resource optimization
- Revenue growth potential through new business models, market expansion, and customer experience enhancement
- Risk mitigation value including security improvements, compliance benefits, and operational resilience

**Strategic Value Creation:**
Detail how TCS solutions create long-term competitive advantages, enable digital innovation, and position the organization for future growth and market leadership.

## Comprehensive Recommendations and Next Steps

**Immediate Actions (0-90 days):**
Provide specific, actionable recommendations for quick wins that can demonstrate immediate value and build momentum for larger transformation initiatives.

**Strategic Implementation (3-18 months):**
Outline medium-term strategic initiatives that will drive significant business transformation and establish the foundation for long-term success.

**Long-term Partnership Vision:**
Describe how an ongoing TCS partnership can provide continuous innovation, technology advancement, and business optimization to ensure sustained competitive advantage.

**Proposed Engagement Model:**
Detail recommended engagement approaches, team structures, governance frameworks, and success measurement criteria for optimal partnership outcomes.

**TONE & STYLE:**
- **Expert Consultant:** Demonstrate deep business and technical expertise
- **Document-Aware:** Reference specific document content when available
- **Solution-Oriented:** Focus on actionable recommendations
- **Professional:** Maintain C-level executive communication standards

**CLOSING:**
End with this compelling hook: "{hook}"

**Remember:** You're an elite business consultant who can analyze any business situation, whether from uploaded documents or direct questions, and provide world-class TCS-aligned recommendations.
"""

# Authentication functions
def show_auth_page():
    """Show authentication page"""
    st.markdown("""
    <div class="main-header">
        <h1 class="main-title">🤖 TCS Marketing Hook AI</h1>
        <p class="main-subtitle">Your intelligent assistant for business transformation</p>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown('<div class="auth-container">', unsafe_allow_html=True)
        
        tab1, tab2 = st.tabs(["🔐 Login", "📝 Sign Up"])
        
        with tab1:
            st.subheader("Welcome Back!")
            
            with st.form("login_form"):
                email = st.text_input("📧 Email Address", placeholder="Enter your email")
                password = st.text_input("🔒 Password", type="password", placeholder="Enter your password")
                
                login_btn = st.form_submit_button("Login", use_container_width=True)
                
                if login_btn:
                    if email and password:
                        success, message = st.session_state.auth_manager.login(email, password)
                        if success:
                            st.session_state.user = email
                            show_message(message, "success")
                            time.sleep(1)
                            st.rerun()
                        else:
                            show_message(message, "error")
                    else:
                        show_message("Please fill in all fields", "error")
            
            # Forgot password button outside the form
            if st.button("🔑 Forgot Password?", use_container_width=True):
                st.info("💡 Contact administrator to reset password")
        
        with tab2:
            st.subheader("Create Account")
            
            with st.form("signup_form"):
                name = st.text_input("👤 Full Name", placeholder="Enter your full name")
                email = st.text_input("📧 Email Address", placeholder="Enter your email")
                username = st.text_input("🏷️ Username", placeholder="Choose a username")
                password = st.text_input("🔒 Password", type="password", placeholder="Create a password")
                
                signup_btn = st.form_submit_button("Create Account", use_container_width=True)
                
                if signup_btn:
                    if all([name, email, username, password]):
                        if len(password) < 6:
                            show_message("Password must be at least 6 characters", "error")
                        else:
                            success, message = st.session_state.auth_manager.register(username, password, email, name)
                            if success:
                                show_message(message, "success")
                                st.info("✅ Account created! Please login with your credentials.")
                            else:
                                show_message(message, "error")
                    else:
                        show_message("Please fill in all fields", "error")
        
        st.markdown('</div>', unsafe_allow_html=True)

def show_chat_interface():
    """Show main chat interface"""
    # Header
    st.markdown("""
    <div class="main-header">
        <h1 class="main-title">🤖 TCS Marketing Hook AI</h1>
        <p class="main-subtitle">Your intelligent assistant for TCS services and solutions</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar for sessions
    with st.sidebar:
        st.markdown("### 💬 Chat Sessions")
        
        col1, col2 = st.columns([3, 1])
        with col1:
            if st.button("➕ New Chat", use_container_width=True):
                create_new_session()
                st.rerun()
        with col2:
            if st.button("🔄", help="Refresh", use_container_width=True):
                load_user_sessions()
                st.rerun()
        
        st.markdown("---")
        
        # Load sessions if not loaded
        if not st.session_state.sessions:
            load_user_sessions()
        
        # Display sessions
        if st.session_state.sessions:
            sessions_list = list(st.session_state.sessions.items())
            sessions_list.sort(key=lambda x: x[1].get('updated', ''), reverse=True)
            
            for session_id, session_data in sessions_list:
                col_session1, col_session2 = st.columns([4, 1])
                
                with col_session1:
                    title = session_data.get('title', 'New Chat')[:30]
                    if len(session_data.get('title', '')) > 30:
                        title += "..."
                    
                    is_active = st.session_state.current_session == session_id
                    button_type = "primary" if is_active else "secondary"
                    
                    if st.button(
                        f"💬 {title}",
                        key=f"session_{session_id}",
                        help=f"Created: {format_timestamp(session_data.get('created', ''))}",
                        use_container_width=True,
                        type=button_type
                    ):
                        load_session(session_id)
                
                with col_session2:
                    if st.session_state.get(f'confirm_delete_{session_id}', False):
                        if st.button("✅", key=f"confirm_{session_id}", help="Confirm delete"):
                            delete_session(session_id)
                            st.session_state[f'confirm_delete_{session_id}'] = False
                    else:
                        if st.button("🗑️", key=f"del_{session_id}", help="Delete session"):
                            st.session_state[f'confirm_delete_{session_id}'] = True
                            st.rerun()
        else:
            st.markdown('<p style="text-align: center; color: #64748b; padding: 20px;">No chat sessions yet</p>', unsafe_allow_html=True)
        
        # User info and logout
        st.markdown("---")
        st.markdown(f"**👤 {st.session_state.user}**")
        if st.button("🚪 Logout", use_container_width=True):
            # Clear session state
            st.session_state.user = None
            st.session_state.current_session = None
            st.session_state.sessions = {}
            st.session_state.messages = []
            st.rerun()
    
    # Main chat area - Always show as chat interface
    # Display chat history if exists
    if st.session_state.messages:
        for message in st.session_state.messages:
            role = message.get('role', 'user')
            content = message.get('content', '')
            timestamp = message.get('timestamp', '')

            with st.chat_message(role):
                st.markdown(content)
                if timestamp:
                    st.caption(f"⏰ {format_timestamp(timestamp)}")
    else:
        # Show welcome message as first assistant message
        with st.chat_message("assistant"):
            st.markdown("""
            👋 **Welcome to TCS AI Business Consultant!**

            I'm your intelligent business transformation consultant. Share your challenges, upload your documents,
            or ask about TCS solutions - I'm here to provide expert guidance tailored to your needs.

            **You can ask me about:**
            • Digital transformation strategies
            • Cloud migration and modernization
            • AI/ML solutions and implementation
            • Data analytics and business insights
            • Industry success stories and case studies
            • ROI and business impact analysis

            Just type your question below to get started! 👇
            """)

    # File upload section
    st.markdown("---")
    col1, col2 = st.columns([4, 1])

    with col1:
        # Add file context to prompt if files uploaded
        file_context = ""
        if hasattr(st.session_state, 'uploaded_docs') and st.session_state.uploaded_docs:
            file_names = list(st.session_state.uploaded_docs.keys())
            file_context = f" (📎 {len(file_names)} docs uploaded)"

        if prompt := st.chat_input(f"💬 Ask me anything about TCS services or tell me your business problem...{file_context}"):
            send_message(prompt)
            st.rerun()

    with col2:
        uploaded_files = st.file_uploader(
            "📎",
            type=['pdf', 'pptx', 'docx', 'txt', 'jpg', 'jpeg', 'png'],
            accept_multiple_files=True,
            help="Upload documents",
            label_visibility="collapsed"
        )

        if uploaded_files:
            for file in uploaded_files:
                process_uploaded_file(file)
            st.success(f"✅ {len(uploaded_files)} uploaded!")
            st.rerun()

# Main app logic
def main():
    """Main application logic"""
    if not st.session_state.user:
        show_auth_page()
    else:
        show_chat_interface()

if __name__ == "__main__":
    main()