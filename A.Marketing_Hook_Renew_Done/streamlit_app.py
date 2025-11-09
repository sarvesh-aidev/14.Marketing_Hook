#!/usr/bin/env python3
"""
AlphaTech Automotive Chat Assistant - Streamlit Version
Professional chatbot for automotive industry insights with user onboarding
"""

import streamlit as st
import json
import os
from datetime import datetime
import time
import uuid
from tempfile import NamedTemporaryFile
from langchain.schema import Document

# Import our existing logic
from chatbot_logic import (
    auth_manager, 
    session_manager, 
    get_embedding_model,
    load_vectorstore,
    process_chat_message,
    build_vectorstore,
    read_txt_file,
    read_pdf_file,
    read_docx_file
)

# Configure Streamlit page
st.set_page_config(
    page_title="AlphaTech Automotive Assistant",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for professional automotive UI with ChatGPT-style file upload
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    * {
        font-family: 'Inter', sans-serif;
    }
    
    .stApp {
        background: linear-gradient(135deg, #0a0a0a 0%, #1a1a1a 100%);
        color: #ffffff;
    }
    
    /* Hide Streamlit branding */
    .stDeployButton {display:none;}
    footer {visibility: hidden;}
    .stDecoration {display:none;}
    #MainMenu {visibility: hidden;}
    
    /* Header styling */
    .main-header {
        background: linear-gradient(90deg, #1e3a8a 0%, #3b82f6 50%, #06b6d4 100%);
        padding: 2rem;
        border-radius: 15px;
        margin-bottom: 2rem;
        text-align: center;
        box-shadow: 0 10px 25px rgba(59, 130, 246, 0.3);
    }
    
    .main-header h1 {
        color: white;
        font-size: 3rem;
        font-weight: 700;
        margin-bottom: 0.5rem;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
    }
    
    .main-header p {
        color: #e2e8f0;
        font-size: 1.2rem;
        font-weight: 400;
    }
    
    /* Input styling */
    .stTextInput > div > div > input {
        background: rgba(15, 23, 42, 0.8);
        color: white;
        border: 1px solid #475569;
        border-radius: 8px;
        font-size: 1rem;
        padding: 0.75rem;
    }
    
    .stTextInput > div > div > input:focus {
        border-color: #3b82f6;
        box-shadow: 0 0 0 1px #3b82f6;
    }
    
    /* Button styling */
    .stButton > button {
        background: linear-gradient(90deg, #3b82f6 0%, #06b6d4 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.75rem 2rem;
        font-weight: 600;
        font-size: 1rem;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 15px rgba(59, 130, 246, 0.4);
    }
    
    /* File uploader styling - ChatGPT style */
    .file-upload-area {
        background: rgba(15, 23, 42, 0.8);
        border: 2px dashed #475569;
        border-radius: 12px;
        padding: 1.5rem;
        margin: 1rem 0;
        text-align: center;
        transition: all 0.3s ease;
    }
    
    .file-upload-area:hover {
        border-color: #3b82f6;
        background: rgba(59, 130, 246, 0.1);
    }
    
    .stFileUploader > div > div > button {
        background: linear-gradient(90deg, #10b981 0%, #059669 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.75rem 2rem;
        font-weight: 600;
        font-size: 1rem;
        transition: all 0.3s ease;
    }
    
    .stFileUploader > div > div > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 15px rgba(16, 185, 129, 0.4);
    }
    
    /* Attached files display */
    .attached-files {
        background: rgba(59, 130, 246, 0.1);
        border: 1px solid rgba(59, 130, 246, 0.3);
        border-radius: 10px;
        padding: 1rem;
        margin: 1rem 0;
    }
    
    .attached-file {
        display: flex;
        align-items: center;
        justify-content: space-between;
        background: rgba(255, 255, 255, 0.05);
        border-radius: 8px;
        padding: 0.75rem;
        margin: 0.5rem 0;
        border-left: 3px solid #3b82f6;
    }
    
    .file-info {
        display: flex;
        align-items: center;
        gap: 0.75rem;
    }
    
    .file-icon {
        font-size: 1.5rem;
    }
    
    .file-details {
        color: #e2e8f0;
    }
    
    .file-name {
        font-weight: 600;
        color: #3b82f6;
    }
    
    .file-size {
        font-size: 0.85rem;
        color: #94a3b8;
    }
    
    .remove-file-btn {
        background: rgba(239, 68, 68, 0.2);
        border: 1px solid rgba(239, 68, 68, 0.3);
        color: #ef4444;
        border-radius: 6px;
        padding: 0.25rem 0.5rem;
        font-size: 0.8rem;
        cursor: pointer;
        transition: all 0.2s ease;
    }
    
    .remove-file-btn:hover {
        background: rgba(239, 68, 68, 0.3);
    }
    
    /* Chat message styling */
    .user-message {
        background: linear-gradient(135deg, #1e40af 0%, #3b82f6 100%);
        padding: 1rem 1.5rem;
        border-radius: 15px 15px 5px 15px;
        margin: 1rem 0 1rem auto;
        max-width: 80%;
        color: white;
        font-weight: 500;
    }
    
    .assistant-message {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
        padding: 1rem 1.5rem;
        border-radius: 15px 15px 15px 5px;
        margin: 1rem auto 1rem 0;
        max-width: 85%;
        border-left: 4px solid #06b6d4;
        color: #e2e8f0;
        line-height: 1.6;
    }
    
    /* Feature highlights */
    .feature-highlight {
        background: rgba(16, 185, 129, 0.1);
        border-left: 4px solid #10b981;
        padding: 1rem;
        margin: 1rem 0;
        border-radius: 0 8px 8px 0;
        color: #d1fae5;
    }
    
    /* Chat input section enhancement */
    .chat-input-section {
        background: rgba(15, 23, 42, 0.8);
        border-radius: 15px;
        padding: 1rem;
        margin: 1rem 0;
        border: 1px solid #475569;
    }
    
    /* Upload success message */
    .upload-success {
        background: rgba(16, 185, 129, 0.2);
        border: 1px solid #10b981;
        border-radius: 8px;
        padding: 0.75rem;
        margin: 0.5rem 0;
        color: #10b981;
        font-size: 0.9rem;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'session_id' not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if 'user_authenticated' not in st.session_state:
    st.session_state.user_authenticated = False

if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

if 'system_ready' not in st.session_state:
    st.session_state.system_ready = False

if 'pending_query' not in st.session_state:
    st.session_state.pending_query = None

if 'show_welcome' not in st.session_state:
    st.session_state.show_welcome = True

if 'uploaded_docs' not in st.session_state:
    st.session_state.uploaded_docs = []

if 'vectorstore_updated' not in st.session_state:
    st.session_state.vectorstore_updated = False

if 'pending_files' not in st.session_state:
    st.session_state.pending_files = []

if 'vectorstore' not in st.session_state:
    st.session_state.vectorstore = None

def initialize_system():
    """Initialize the AlphaTech system"""
    if not st.session_state.system_ready:
        with st.spinner("🔄 Initializing AlphaTech Automotive Intelligence..."):
            try:
                st.session_state.vectorstore = load_vectorstore()
                st.session_state.system_ready = True
                return True
            except Exception as e:
                st.error(f"❌ System initialization failed: {str(e)}")
                return False
    return True

def process_uploaded_file(uploaded_file):
    """Process uploaded file and extract text content"""
    try:
        with NamedTemporaryFile(delete=False, suffix=f".{uploaded_file.name.split('.')[-1]}") as tmp_file:
            tmp_file.write(uploaded_file.getvalue())
            tmp_path = tmp_file.name
        
        content = ""
        if uploaded_file.type == "text/plain" or uploaded_file.name.endswith('.txt'):
            content = read_txt_file(tmp_path)
        elif uploaded_file.type == "application/pdf" or uploaded_file.name.endswith('.pdf'):
            content = read_pdf_file(tmp_path)
        elif uploaded_file.type in [
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/msword"
        ] or uploaded_file.name.endswith('.docx'):
            content = read_docx_file(tmp_path)
        
        try:
            os.unlink(tmp_path)
        except:
            pass
        
        return content
    except Exception as e:
        st.error(f"Error processing {uploaded_file.name}: {str(e)}")
        return ""

def update_vectorstore_with_docs():
    """Update vectorstore with uploaded documents"""
    if st.session_state.uploaded_docs and not st.session_state.vectorstore_updated:
        with st.spinner("🔄 Updating knowledge base with your documents..."):
            try:
                new_docs = []
                for doc_info in st.session_state.uploaded_docs:
                    doc = Document(
                        page_content=doc_info['content'],
                        metadata={
                            "source": doc_info['filename'],
                            "type": "uploaded_file",
                            "uploaded_at": doc_info['uploaded_at'],
                            "size": doc_info['size']
                        }
                    )
                    new_docs.append(doc)
                
                st.session_state.vectorstore = build_vectorstore(extra_docs=new_docs)
                st.session_state.vectorstore_updated = True
                st.success("✅ Knowledge base updated with your documents!")
                return True
            except Exception as e:
                st.error(f"❌ Failed to update knowledge base: {str(e)}")
                return False
    return True

def render_header():
    """Render the main application header"""
    st.markdown("""
    <div class="main-header">
        <h1>🚗 AlphaTech Automotive Assistant</h1>
        <p>Your intelligent partner for automotive industry insights and solutions</p>
    </div>
    """, unsafe_allow_html=True)

def render_welcome_message():
    """Render the welcome message using pure Streamlit components"""
    if st.session_state.show_welcome:
        with st.container():
            st.markdown("## 👋 Welcome to AlphaTech's Automotive Intelligence Platform!")
            
            st.markdown("### I can help you with comprehensive automotive expertise including:")
            
            col1, col2 = st.columns([1, 20])
            
            with col2:
                st.markdown("""
                🚗 **Connected Vehicle Solutions** - Smart automotive ecosystems and IoT integration
                
                ⚡ **Electric Vehicle Technology** - EV innovation, battery management, and charging solutions
                
                🤖 **Autonomous Driving Systems** - ADAS, self-driving technologies, and safety systems
                
                📊 **Automotive Analytics** - Data-driven insights and predictive maintenance
                
                🔧 **Software-Defined Vehicles** - Next-gen automotive software platforms and OTA updates
                """)
            
            st.markdown("---")
            
            if st.session_state.uploaded_docs:
                st.markdown("### 📁 Your Uploaded Documents:")
                for doc in st.session_state.uploaded_docs:
                    st.markdown(f"📄 **{doc['filename']}** ({doc['size']:,} characters)")
                st.markdown("---")
            
            st.markdown("### 💡 **What automotive challenge can I help you solve today?**")
            st.markdown("*💡 Tip: You can attach documents (PDF, DOCX, TXT) along with your questions below*")

def render_user_onboarding():
    """Render user onboarding form when there's a pending query"""
    st.info(f"**Your Question:** {st.session_state.pending_query}")
    
    if st.session_state.pending_files:
        st.markdown("**📎 Attached Files:**")
        for file_info in st.session_state.pending_files:
            st.markdown(f"📄 {file_info['filename']} ({file_info['size']:,} characters)")
    
    st.markdown("## 🚀 Get Personalized Automotive Insights")
    st.markdown("To provide you with the most relevant and tailored automotive solutions, please share some quick details:")
    
    with st.form("user_onboarding", clear_on_submit=False):
        col1, col2 = st.columns(2)
        
        with col1:
            name = st.text_input("👤 Full Name *", placeholder="Enter your full name")
            email = st.text_input("📧 Email Address *", placeholder="your.email@company.com")
        
        with col2:
            company = st.text_input("🏢 Company Name *", placeholder="Your company name")
            
        submitted = st.form_submit_button("🚀 Submit & Get My Answer", use_container_width=True)
        
        if submitted:
            if not name or not email or not company:
                st.error("❌ Please fill in all required fields to get your personalized response")
            elif "@" not in email:
                st.error("❌ Please enter a valid email address")
            else:
                # Save user data - FIXED FOR ADMIN SYNC
                user_id = auth_manager.save_user(
                    name=name.strip(),
                    email=email.strip().lower(),
                    company=company.strip(),
                    session_id=st.session_state.session_id
                )
                
                if user_id:
                    st.session_state.user_authenticated = True
                    st.session_state.show_welcome = False
                    st.success(f"✅ Thank you, {name}! Processing your question now...")
                    
                    # Add pending files to uploaded docs
                    st.session_state.uploaded_docs.extend(st.session_state.pending_files)
                    st.session_state.pending_files = []
                    
                    # Process the pending query
                    if st.session_state.pending_query:
                        process_pending_query()
                    
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error("❌ Failed to register. Please try again.")

def process_pending_query():
    """Process the user's pending query"""
    if st.session_state.pending_query and st.session_state.vectorstore:
        try:
            update_vectorstore_with_docs()
            
            st.session_state.chat_history.append({
                "role": "user",
                "content": st.session_state.pending_query,
                "sources": []
            })
            
            result = process_chat_message(
                st.session_state.pending_query, 
                st.session_state.session_id, 
                st.session_state.vectorstore
            )
            
            st.session_state.chat_history.append({
                "role": "assistant",
                "content": result["response"],
                "sources": result["sources"]
            })
            
            st.session_state.pending_query = None
            
        except Exception as e:
            st.session_state.chat_history.append({
                "role": "assistant",
                "content": f"I apologize, but I'm experiencing technical difficulties. Please try rephrasing your question. Error: {str(e)}",
                "sources": []
            })

def render_chat_interface():
    """Render the main chat interface"""
    for message in st.session_state.chat_history:
        if message["role"] == "user":
            with st.chat_message("user"):
                st.write(message["content"])
        else:
            with st.chat_message("assistant"):
                st.markdown(message["content"])

def render_chatgpt_style_file_upload():
    """Render ChatGPT-style file upload area above chat input"""
    st.markdown("### 📎 Attach Documents")
    
    uploaded_files = st.file_uploader(
        "Upload PDF, DOCX, or TXT files to enhance the conversation",
        type=['pdf', 'docx', 'txt'],
        accept_multiple_files=True,
        help="Upload automotive documents for more relevant responses",
        label_visibility="collapsed"
    )
    
    if uploaded_files:
        for uploaded_file in uploaded_files:
            existing_files = [doc['filename'] for doc in st.session_state.uploaded_docs]
            pending_files = [doc['filename'] for doc in st.session_state.pending_files]
            
            if uploaded_file.name not in existing_files and uploaded_file.name not in pending_files:
                content = process_uploaded_file(uploaded_file)
                
                if content.strip():
                    file_info = {
                        'filename': uploaded_file.name,
                        'content': content,
                        'size': len(content),
                        'uploaded_at': datetime.now().isoformat(),
                        'type': uploaded_file.type
                    }
                    
                    if st.session_state.user_authenticated:
                        st.session_state.uploaded_docs.append(file_info)
                        st.session_state.vectorstore_updated = False
                        st.success(f"✅ {uploaded_file.name} attached successfully!")
                    else:
                        st.session_state.pending_files.append(file_info)
                        st.success(f"✅ {uploaded_file.name} will be attached to your conversation!")
                else:
                    st.error(f"❌ Could not extract content from {uploaded_file.name}")
    
    all_files = st.session_state.uploaded_docs + st.session_state.pending_files
    if all_files:
        st.markdown("**📎 Attached Files:**")
        for i, doc in enumerate(all_files):
            col1, col2 = st.columns([5, 1])
            
            with col1:
                file_icon = "📄" if doc['filename'].endswith('.pdf') else "📝" if doc['filename'].endswith('.docx') else "📋"
                st.markdown(f"{file_icon} **{doc['filename']}** ({doc['size']:,} characters)")
            
            with col2:
                if st.button("🗑️", key=f"remove_file_{i}", help="Remove file"):
                    if doc in st.session_state.uploaded_docs:
                        st.session_state.uploaded_docs.remove(doc)
                        st.session_state.vectorstore_updated = False
                    if doc in st.session_state.pending_files:
                        st.session_state.pending_files.remove(doc)
                    st.rerun()

def render_sidebar():
    """Render sidebar with features and info"""
    with st.sidebar:
        st.markdown("## 🚗 AlphaTech Features")
        
        st.markdown("### 🎯 Specialized Expertise")
        st.write("• Connected Vehicle Solutions")
        st.write("• Electric Vehicle Innovation")
        st.write("• Autonomous Driving Systems")
        st.write("• Automotive Data Analytics")
        st.write("• Software-Defined Vehicles")
        
        st.markdown("### 💡 Why Choose AlphaTech?")
        
        st.markdown("""
        <div class="feature-highlight">
            <strong>✨ Industry Leadership</strong><br>
            Cutting-edge automotive solutions trusted by global OEMs
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        <div class="feature-highlight">
            <strong>🔬 Innovation Focus</strong><br>
            Advanced R&D in AI, IoT, and automotive technologies
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        <div class="feature-highlight">
            <strong>🌐 Global Scale</strong><br>
            Worldwide delivery capabilities and automotive expertise
        </div>
        """, unsafe_allow_html=True)
        
        # Session info
        if st.session_state.user_authenticated:
            user_data = auth_manager.get_user_by_session(st.session_state.session_id)
            if user_data:
                st.markdown("---")
                st.markdown("### 👤 Your Profile")
                st.write(f"**Name:** {user_data.get('name', 'N/A')}")
                st.write(f"**Company:** {user_data.get('company', 'N/A')}")
                st.write(f"**Queries:** {user_data.get('total_queries', 0)}")
        
        # Clear chat button
        if st.button("🗑️ Clear Conversation", use_container_width=True):
            st.session_state.chat_history = []
            st.session_state.show_welcome = True
            st.session_state.uploaded_docs = []
            st.session_state.pending_files = []
            st.rerun()

def main():
    """Main application function"""
    render_header()
    
    if not initialize_system():
        st.stop()
    
    render_sidebar()
    
    if not st.session_state.user_authenticated and st.session_state.pending_query:
        render_user_onboarding()
    elif st.session_state.show_welcome and not st.session_state.chat_history:
        render_welcome_message()
        st.markdown("---")
        render_chatgpt_style_file_upload()
    else:
        render_chat_interface()
        if st.session_state.user_authenticated:
            render_chatgpt_style_file_upload()
    
    # Chat input - ALWAYS at the bottom
    if st.session_state.show_welcome and not st.session_state.chat_history:
        file_count = len(st.session_state.pending_files)
        file_indicator = f" (📎 {file_count} files attached)" if file_count > 0 else ""
        user_input = st.chat_input(f"Ask me about automotive solutions, technologies, or industry insights...{file_indicator}")
        
        if user_input:
            if not st.session_state.user_authenticated:
                st.session_state.pending_query = user_input
                st.session_state.show_welcome = False
                st.rerun()
                
    elif not st.session_state.pending_query:
        file_count = len(st.session_state.uploaded_docs)
        file_indicator = f" (📎 {file_count} docs in context)" if file_count > 0 else ""
        user_input = st.chat_input(f"Ask me about automotive solutions, technologies, or industry insights...{file_indicator}")
        
        if user_input:
            if not st.session_state.user_authenticated:
                st.session_state.pending_query = user_input
                st.session_state.show_welcome = False
                st.rerun()
            else:
                update_vectorstore_with_docs()
                
                st.session_state.chat_history.append({
                    "role": "user", 
                    "content": user_input,
                    "sources": []
                })
                
                with st.spinner("🔄 AlphaTech is analyzing your query..."):
                    try:
                        result = process_chat_message(
                            user_input, 
                            st.session_state.session_id, 
                            st.session_state.vectorstore
                        )
                        
                        st.session_state.chat_history.append({
                            "role": "assistant",
                            "content": result["response"],
                            "sources": result["sources"]
                        })
                        
                    except Exception as e:
                        st.session_state.chat_history.append({
                            "role": "assistant",
                            "content": f"I apologize, but I'm experiencing technical difficulties. Please try rephrasing your question. Error: {str(e)}",
                            "sources": []
                        })
                
                st.rerun()

if __name__ == "__main__":
    main()
