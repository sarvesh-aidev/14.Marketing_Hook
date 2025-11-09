#!/usr/bin/env python3
"""
AlphaTech Automotive Assistant - Enhanced Admin Panel
Complete admin dashboard with perfect data synchronization and smart user management
"""

import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from collections import Counter, defaultdict

# Import existing logic
from chatbot_logic import (
    auth_manager,
    session_manager,
    get_chat_analytics,
    USER_DB_FILE,
    CHAT_LOG_FILE,
    SESSIONS_FILE,
    configure_gemini
)

# Configure Streamlit page
st.set_page_config(
    page_title="AlphaTech Admin Panel",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Admin credentials
ADMIN_CREDENTIALS = {
    "admin": "admin123",
    "manager": "manager123",
    "alphatech": "alpha2024"
}

# Complete dark theme CSS with enhanced sidebar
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
    
    /* Enhanced Sidebar */
    .css-1d391kg {
        background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
        border-right: 2px solid #334155;
        box-shadow: 4px 0 15px rgba(0, 0, 0, 0.3);
    }
    
    .sidebar-header {
        background: linear-gradient(135deg, #3b82f6 0%, #1e40af 100%);
        padding: 1.5rem;
        margin: -1rem -1rem 1rem -1rem;
        border-radius: 0 0 15px 15px;
        text-align: center;
        box-shadow: 0 4px 15px rgba(59, 130, 246, 0.3);
    }
    
    .sidebar-header h3 {
        color: white;
        margin: 0;
        font-size: 1.3rem;
        font-weight: 600;
    }
    
    .sidebar-header p {
        color: rgba(255, 255, 255, 0.9);
        margin: 0.5rem 0 0 0;
        font-size: 0.9rem;
    }
    
    .sidebar-section {
        background: rgba(15, 23, 42, 0.6);
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 1rem;
        margin: 1rem 0;
        backdrop-filter: blur(10px);
    }
    
    .sidebar-section h4 {
        color: #3b82f6;
        font-size: 1rem;
        font-weight: 600;
        margin-bottom: 0.8rem;
        text-align: center;
    }
    
    .sidebar-stat {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 0.5rem 0;
        border-bottom: 1px solid rgba(51, 65, 85, 0.3);
    }
    
    .sidebar-stat:last-child {
        border-bottom: none;
    }
    
    .stat-label {
        color: #94a3b8;
        font-size: 0.85rem;
    }
    
    .stat-value {
        color: #10b981;
        font-weight: 600;
        font-size: 0.9rem;
    }
    
    /* Header */
    .admin-header {
        background: linear-gradient(90deg, #1e3a8a 0%, #3b82f6 50%, #06b6d4 100%);
        padding: 2rem;
        border-radius: 15px;
        margin-bottom: 2rem;
        text-align: center;
        box-shadow: 0 10px 25px rgba(59, 130, 246, 0.3);
    }
    
    .admin-header h1 {
        color: white;
        font-size: 3rem;
        font-weight: 700;
        margin-bottom: 0.5rem;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
    }
    
    .admin-header p {
        color: #e2e8f0;
        font-size: 1.2rem;
        font-weight: 400;
    }
    
    /* User Card Styling - No HTML in streamlit display */
    .user-card-container {
        background: linear-gradient(135deg, rgba(15, 23, 42, 0.9) 0%, rgba(30, 41, 59, 0.9) 100%);
        border: 1px solid #475569;
        border-radius: 16px;
        padding: 1.5rem;
        box-shadow: 0 8px 25px rgba(0, 0, 0, 0.3);
        transition: all 0.3s ease;
        margin: 1rem 0;
        position: relative;
        overflow: hidden;
    }
    
    .user-card-container::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 4px;
        background: linear-gradient(90deg, #3b82f6 0%, #10b981 100%);
    }
    
    .user-card-container:hover {
        transform: translateY(-3px);
        box-shadow: 0 12px 35px rgba(0, 0, 0, 0.4);
        border-color: #3b82f6;
    }
    
    /* Metric Cards */
    .metric-card {
        background: linear-gradient(135deg, rgba(15, 23, 42, 0.9) 0%, rgba(30, 41, 59, 0.9) 100%);
        border: 1px solid #475569;
        border-radius: 15px;
        padding: 2rem;
        text-align: center;
        box-shadow: 0 8px 25px rgba(0, 0, 0, 0.3);
        transition: all 0.3s ease;
        margin: 0.5rem 0;
    }
    
    .metric-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 12px 30px rgba(0, 0, 0, 0.4);
        border-color: #3b82f6;
    }
    
    .metric-number {
        font-size: 3rem;
        font-weight: 700;
        color: #3b82f6;
        margin-bottom: 0.5rem;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
    }
    
    .metric-label {
        color: #94a3b8;
        font-size: 1rem;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        font-weight: 500;
    }
    
    .metric-card.green .metric-number {
        color: #10b981;
    }
    
    .metric-card.purple .metric-number {
        color: #8b5cf6;
    }
    
    .metric-card.orange .metric-number {
        color: #f59e0b;
    }
    
    /* Other existing styles for chat, sources, etc. */
    .user-list-item {
        background: rgba(15, 23, 42, 0.8);
        border: 1px solid #475569;
        border-radius: 12px;
        padding: 1.2rem;
        margin: 0.8rem 0;
        cursor: pointer;
        transition: all 0.3s ease;
    }
    
    .user-list-item:hover {
        border-color: #3b82f6;
        background: rgba(59, 130, 246, 0.1);
        transform: translateX(5px);
    }
    
    .user-list-item.selected {
        border-color: #10b981;
        background: rgba(16, 185, 129, 0.15);
    }
    
    .user-name-main {
        font-size: 1.2rem;
        font-weight: 600;
        color: #e2e8f0;
        margin-bottom: 0.3rem;
    }
    
    .user-company-main {
        color: #94a3b8;
        font-size: 0.9rem;
    }
    
    .user-stats-main {
        display: flex;
        gap: 0.8rem;
        align-items: center;
        margin-top: 0.5rem;
    }
    
    .stat-small {
        background: rgba(59, 130, 246, 0.2);
        color: #3b82f6;
        padding: 0.3rem 0.6rem;
        border-radius: 12px;
        font-size: 0.8rem;
        font-weight: 500;
    }
    
    .conversation-container {
        background: rgba(15, 23, 42, 0.6);
        border: 1px solid #475569;
        border-radius: 15px;
        padding: 1.5rem;
        margin: 1rem 0;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.3);
    }
    
    .conversation-title {
        font-size: 1.3rem;
        font-weight: 600;
        color: #10b981;
    }
    
    .full-chat {
        background: rgba(30, 41, 59, 0.8);
        border: 1px solid #64748b;
        border-radius: 12px;
        padding: 1.5rem;
        margin: 1rem 0;
    }
    
    .chat-exchange {
        margin: 1.5rem 0;
        padding: 1rem 0;
        border-bottom: 1px solid rgba(100, 116, 139, 0.3);
    }
    
    .chat-exchange:last-child {
        border-bottom: none;
    }
    
    .message-bubble {
        margin: 1rem 0;
        padding: 1rem;
        border-radius: 12px;
        border-left: 4px solid;
    }
    
    .user-message {
        background: rgba(59, 130, 246, 0.15);
        border-left-color: #3b82f6;
        margin-left: 1rem;
    }
    
    .bot-message {
        background: rgba(16, 185, 129, 0.15);
        border-left-color: #10b981;
        margin-right: 1rem;
    }
    
    .message-label {
        font-size: 0.8rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 0.5rem;
    }
    
    .user-message .message-label {
        color: #3b82f6;
    }
    
    .bot-message .message-label {
        color: #10b981;
    }
    
    .message-text {
        color: #e2e8f0;
        line-height: 1.6;
        font-size: 0.95rem;
    }
    
    .ai-summary {
        background: linear-gradient(135deg, rgba(139, 92, 246, 0.2) 0%, rgba(124, 58, 237, 0.15) 100%);
        border: 1px solid rgba(139, 92, 246, 0.4);
        border-radius: 15px;
        padding: 1.5rem;
        margin: 1rem 0;
        box-shadow: 0 4px 15px rgba(139, 92, 246, 0.1);
    }
    
    .summary-header {
        color: #a855f7;
        font-size: 1.2rem;
        font-weight: 600;
        margin-bottom: 1rem;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    
    .summary-content {
        color: #e2e8f0;
        line-height: 1.7;
    }
    
    .source-tags {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
        margin: 1rem 0;
    }
    
    .source-tag {
        background: rgba(245, 158, 11, 0.2);
        color: #f59e0b;
        border: 1px solid rgba(245, 158, 11, 0.4);
        padding: 0.3rem 0.8rem;
        border-radius: 16px;
        font-size: 0.8rem;
        font-weight: 500;
    }
    
    /* Buttons */
    .stButton > button {
        background: linear-gradient(90deg, #3b82f6 0%, #06b6d4 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.75rem 2rem;
        font-weight: 600;
        font-size: 1rem;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(59, 130, 246, 0.3);
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(59, 130, 246, 0.4);
    }
    
    /* Inputs */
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
    
    .stSelectbox > div > div > select {
        background: rgba(15, 23, 42, 0.8);
        color: white;
        border: 1px solid #475569;
        border-radius: 8px;
    }
    
    .stDateInput > div > div > input {
        background: rgba(15, 23, 42, 0.8);
        color: white;
        border: 1px solid #475569;
        border-radius: 8px;
    }
    
    .login-container {
        background: rgba(15, 23, 42, 0.9);
        border: 1px solid #475569;
        border-radius: 20px;
        padding: 3rem;
        box-shadow: 0 20px 40px rgba(0, 0, 0, 0.5);
        max-width: 500px;
        margin: 2rem auto;
    }
    
    .success-msg {
        background: rgba(16, 185, 129, 0.2);
        border: 1px solid rgba(16, 185, 129, 0.4);
        color: #10b981;
        padding: 1rem;
        border-radius: 12px;
        margin: 1rem 0;
        font-weight: 500;
    }
    
    .error-msg {
        background: rgba(239, 68, 68, 0.2);
        border: 1px solid rgba(239, 68, 68, 0.4);
        color: #ef4444;
        padding: 1rem;
        border-radius: 12px;
        margin: 1rem 0;
        font-weight: 500;
    }
    
    .section-header {
        color: #e2e8f0;
        font-size: 1.8rem;
        font-weight: 600;
        margin: 2rem 0 1rem 0;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid #475569;
    }
    
    .info-card {
        background: rgba(15, 23, 42, 0.8);
        border: 1px solid #475569;
        border-radius: 15px;
        padding: 2rem;
        margin: 1rem 0;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.3);
        text-align: center;
    }
    
    .info-card h3 {
        color: #3b82f6;
        margin-bottom: 1rem;
    }
    
    .info-card p {
        color: #94a3b8;
        line-height: 1.6;
    }
    
    .stDataFrame > div {
        background: rgba(15, 23, 42, 0.8);
        border: 1px solid #475569;
        border-radius: 12px;
        color: white;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'admin_authenticated' not in st.session_state:
    st.session_state.admin_authenticated = False

if 'admin_user' not in st.session_state:
    st.session_state.admin_user = None

if 'selected_user_id' not in st.session_state:
    st.session_state.selected_user_id = None

if 'conversation_summaries' not in st.session_state:
    st.session_state.conversation_summaries = {}

if 'user_summaries' not in st.session_state:
    st.session_state.user_summaries = {}

def admin_login():
    """Admin login interface"""
    st.markdown("""
    <div class="admin-header">
        <h1>⚙️ AlphaTech Admin Panel</h1>
        <p>Complete dashboard for system management and analytics</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown('<div class="login-container">', unsafe_allow_html=True)
    st.markdown("### 🔐 Administrator Login")
    
    with st.form("admin_login"):
        username = st.text_input("👤 Username", placeholder="Enter admin username")
        password = st.text_input("🔒 Password", type="password", placeholder="Enter password")
        
        submitted = st.form_submit_button("🚀 Access Panel", use_container_width=True)
        
        if submitted:
            if username in ADMIN_CREDENTIALS and ADMIN_CREDENTIALS[username] == password:
                st.session_state.admin_authenticated = True
                st.session_state.admin_user = username
                st.markdown('<div class="success-msg">✅ Access granted! Loading dashboard...</div>', unsafe_allow_html=True)
                st.rerun()
            else:
                st.markdown('<div class="error-msg">❌ Invalid credentials. Please try again.</div>', unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)

def load_user_data():
    """Load user database"""
    try:
        if os.path.exists(USER_DB_FILE):
            with open(USER_DB_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {"users": {}, "total_users": 0}
    except Exception as e:
        print(f"Error loading user data: {e}")
        return {"users": {}, "total_users": 0}

def load_chat_logs():
    """Load chat logs"""
    try:
        if os.path.exists(CHAT_LOG_FILE):
            logs = []
            with open(CHAT_LOG_FILE, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        logs.append(json.loads(line.strip()))
                    except:
                        continue
            return logs
        return []
    except Exception as e:
        print(f"Error loading chat logs: {e}")
        return []

def generate_ai_summary(conversations, user_name):
    """Generate AI summary using Gemini"""
    try:
        text = ""
        for conv in conversations[-5:]:
            text += f"User: {conv.get('query', '')}\n"
            response = conv.get('response', '')[:150]
            text += f"Assistant: {response}...\n\n"
        
        prompt = f"""
        Create a professional admin summary for {user_name}'s conversations with AlphaTech Automotive Assistant.

        CONVERSATIONS:
        {text}

        Provide a concise summary:

        **🎯 Session Overview**
        [Brief description of user's main activities]

        **📋 Key Topics**
        • [Primary topic 1]
        • [Primary topic 2] 
        • [Primary topic 3]

        **💼 User Profile**
        [User's needs and business focus]

        **🔍 Business Value**
        [Potential opportunities or insights]

        Keep it professional and actionable.
        """
        
        model = configure_gemini()
        response = model.generate_content(prompt)
        return response.text
        
    except Exception as e:
        return f"Summary generation failed: {str(e)}"

def generate_conversation_summary(user_conversations, user_name, conversation_date):
    """Generate AI summary for a specific conversation"""
    try:
        conversation_text = ""
        for conv in user_conversations:
            conversation_text += f"User: {conv.get('query', '')}\n"
            response = conv.get('response', '')
            if len(response) > 200:
                response = response[:200] + "..."
            conversation_text += f"Assistant: {response}\n\n"
        
        prompt = f"""
        Analyze this conversation between {user_name} and AlphaTech Automotive Assistant on {conversation_date}.

        CONVERSATION:
        {conversation_text}

        Create a short summary:

        **🎯 Conversation Summary**
        [2-3 sentences describing what was discussed]

        **📋 Key Questions**
        • [Question topic 1]
        • [Question topic 2] 

        **💼 Business Focus**
        [What they were trying to achieve]

        **🔍 Opportunities**
        [Potential follow-up or business value]

        Keep it concise and business-focused.
        """
        
        model = configure_gemini()
        response = model.generate_content(prompt)
        return response.text
        
    except Exception as e:
        return f"Could not generate summary: {str(e)}"

def render_enhanced_users():
    """Enhanced user management using Streamlit components properly"""
    st.markdown("""
    <div class="admin-header">
        <h1>👥 User Management</h1>
        <p>Comprehensive user analytics and profile management</p>
    </div>
    """, unsafe_allow_html=True)
    
    user_data = load_user_data()
    chat_logs = load_chat_logs()
    
    if user_data.get("users"):
        users = user_data["users"]
        total_users = len(users)
        active_users = len([u for u in users.values() if u.get("total_queries", 0) > 0])
        total_queries = sum(user.get("total_queries", 0) for user in users.values())
        today_active = len([log for log in chat_logs if log.get('timestamp', '')[:10] == datetime.now().strftime('%Y-%m-%d')])
        
        # Overview metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-number">{total_users}</div>
                <div class="metric-label">Total Users</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
            <div class="metric-card green">
                <div class="metric-number">{active_users}</div>
                <div class="metric-label">Active Users</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown(f"""
            <div class="metric-card purple">
                <div class="metric-number">{total_queries}</div>
                <div class="metric-label">Total Queries</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            st.markdown(f"""
            <div class="metric-card orange">
                <div class="metric-number">{today_active}</div>
                <div class="metric-label">Today Active</div>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown('<div class="section-header">📋 User Profiles & Analytics</div>', unsafe_allow_html=True)
        
        # Display users using Streamlit components properly (no HTML content display)
        for user_id, user in users.items():
            user_logs = [log for log in chat_logs if log.get('user_id') == user_id]
            total_convs = len(user_logs)
            last_activity = user.get('last_activity', user.get('registered_at', ''))[:10]
            is_active = user.get('total_queries', 0) > 0
            days_active = (datetime.now() - datetime.fromisoformat(user.get('registered_at', datetime.now().isoformat())[:19])).days
            
            # User card container using CSS class
            st.markdown('<div class="user-card-container">', unsafe_allow_html=True)
            
            # User header info using columns
            col_header1, col_header2 = st.columns([3, 1])
            
            with col_header1:
                st.markdown(f"### 👤 {user['name']}")
                st.markdown(f"**🏢 Company:** {user['company']}")
                st.markdown(f"**📧 Email:** {user['email']}")
            
            with col_header2:
                status_text = "🟢 Active" if is_active else "⚪ Inactive"
                st.markdown(f"**Status:** {status_text}")
            
            # User metrics using Streamlit columns
            st.markdown("**📊 User Metrics**")
            col_m1, col_m2, col_m3 = st.columns(3)
            
            with col_m1:
                st.metric("Queries", user.get('total_queries', 0))
            
            with col_m2:
                st.metric("Conversations", total_convs)
            
            with col_m3:
                st.metric("Days Active", days_active)
            
            # User details using Streamlit columns
            st.markdown("**📋 Account Details**")
            col_d1, col_d2 = st.columns(2)
            
            with col_d1:
                st.markdown(f"**Registered:** {user['registered_at'][:10]}")
                st.markdown(f"**User ID:** {user_id[:8]}...")
            
            with col_d2:
                st.markdown(f"**Last Active:** {last_activity}")
                st.markdown(f"**Account Status:** {'Premium' if total_convs > 10 else 'Standard'}")
            
            # Summary button
            col_btn1, col_btn2 = st.columns([3, 1])
            with col_btn2:
                if st.button(f"📊 AI Summary", key=f"summary_{user_id}", type="primary"):
                    if user_logs:
                        with st.spinner("🤖 Generating comprehensive user summary..."):
                            summary = generate_ai_summary(user_logs, user['name'])
                            st.session_state.user_summaries[user_id] = summary
                    else:
                        st.warning("No conversations found for this user.")
            
            st.markdown('</div>', unsafe_allow_html=True)
            
            # Display summary if generated
            if user_id in st.session_state.user_summaries:
                st.markdown(f"""
                <div class="ai-summary">
                    <div class="summary-header">🤖 AI-Powered User Analysis - {user['name']}</div>
                    <div class="summary-content">{st.session_state.user_summaries[user_id]}</div>
                </div>
                """, unsafe_allow_html=True)
                
                if st.button(f"❌ Close Summary", key=f"close_{user_id}"):
                    del st.session_state.user_summaries[user_id]
                    st.rerun()
            
            st.markdown("---")
        
        # Export functionality
        if st.button("📥 Export All User Data", type="primary"):
            users_list = []
            for user_id, user in users.items():
                user_logs = [log for log in chat_logs if log.get('user_id') == user_id]
                users_list.append({
                    "User ID": user_id,
                    "Name": user["name"],
                    "Email": user["email"],
                    "Company": user["company"],
                    "Registered": user["registered_at"][:10],
                    "Total Queries": user.get("total_queries", 0),
                    "Total Conversations": len(user_logs),
                    "Last Activity": user.get("last_activity", "N/A")[:10],
                    "Status": "Active" if user.get("total_queries", 0) > 0 else "Inactive"
                })
            
            df = pd.DataFrame(users_list)
            csv = df.to_csv(index=False)
            st.download_button(
                "💾 Download Complete User Report",
                csv,
                f"alphatech_users_complete_{datetime.now().strftime('%Y%m%d')}.csv",
                "text/csv"
            )
    else:
        st.markdown("""
        <div class="info-card">
            <h3>👥 No Users Registered</h3>
            <p>User profiles will appear here once people start using the AlphaTech Assistant. The enhanced user management system will show detailed analytics and AI-powered insights for each user.</p>
        </div>
        """, unsafe_allow_html=True)

def render_smart_chats():
    """Smart chat management with user selection - KEEP EXACTLY AS IS"""
    st.markdown("""
    <div class="admin-header">
        <h1>💬 Smart Chat Management</h1>
        <p>Select users to view their complete conversation history</p>
    </div>
    """, unsafe_allow_html=True)
    
    user_data = load_user_data()
    chat_logs = load_chat_logs()
    
    if not user_data.get("users"):
        st.markdown("""
        <div class="info-card">
            <h3>👥 No Users Yet</h3>
            <p>No users have registered. Conversations will appear here once people start using AlphaTech Assistant.</p>
        </div>
        """, unsafe_allow_html=True)
        return
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.markdown('<div class="section-header">👥 User List</div>', unsafe_allow_html=True)
        
        users = user_data["users"]
        for user_id, user in users.items():
            user_logs = [log for log in chat_logs if log.get('user_id') == user_id]
            total_convs = len(user_logs)
            last_activity = user.get('last_activity', user.get('registered_at', ''))[:10]
            
            is_selected = st.session_state.selected_user_id == user_id
            
            st.markdown(f"""
            <div class="user-list-item {'selected' if is_selected else ''}">
                <div class="user-name-main">👤 {user['name']}</div>
                <div class="user-company-main">🏢 {user['company']}</div>
                <div class="user-stats-main">
                    <div class="stat-small">💬 {total_convs}</div>
                    <div class="stat-small">📅 {last_activity}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            if st.button(f"📋 View Chats", key=f"select_{user_id}", use_container_width=True):
                st.session_state.selected_user_id = user_id
                st.rerun()
    
    with col2:
        if st.session_state.selected_user_id:
            selected_user = users[st.session_state.selected_user_id]
            user_conversations = [log for log in chat_logs if log.get('user_id') == st.session_state.selected_user_id]
            
            st.markdown(f'<div class="section-header">💬 {selected_user["name"]} - Complete Conversation History</div>', unsafe_allow_html=True)
            
            if user_conversations:
                conversations_by_date = defaultdict(list)
                for conv in user_conversations:
                    date = conv.get('timestamp', '')[:10]
                    conversations_by_date[date].append(conv)
                
                for date, daily_convs in sorted(conversations_by_date.items(), reverse=True):
                    st.markdown(f"""
                    <div class="conversation-container">
                        <div class="chat-header">
                            <div class="conversation-title">📅 Conversation - {date}</div>
                            <div class="chat-time">💬 {len(daily_convs)} exchanges</div>
                        </div>
                        <div class="full-chat">
                    """, unsafe_allow_html=True)
                    
                    for i, conv in enumerate(daily_convs):
                        st.markdown(f"""
                        <div class="chat-exchange">
                            <div class="message-bubble user-message">
                                <div class="message-label">👤 User Question #{i+1}</div>
                                <div class="message-text">{conv.get('query', 'N/A')}</div>
                            </div>
                            <div class="message-bubble bot-message">
                                <div class="message-label">🤖 AI Response</div>
                                <div class="message-text">{conv.get('response', 'N/A')}</div>
                            </div>
                        """, unsafe_allow_html=True)
                        
                        sources = conv.get('sources', [])
                        if sources:
                            st.markdown('<div class="source-tags">', unsafe_allow_html=True)
                            for source in sources[:4]:
                                source_type = source.get('metadata', {}).get('type', 'unknown')
                                source_name = source.get('metadata', {}).get('source', 'Unknown')[:20]
                                
                                icon = "🌐" if source_type == 'web_scrape' else "📄" if source_type == 'pdf' else "📎"
                                st.markdown(f'<span class="source-tag">{icon} {source_name}</span>', unsafe_allow_html=True)
                            st.markdown('</div>', unsafe_allow_html=True)
                        
                        st.markdown('</div>', unsafe_allow_html=True)
                    
                    st.markdown('</div>', unsafe_allow_html=True)
                    
                    # Summary button
                    col_summary1, col_summary2 = st.columns([3, 1])
                    with col_summary2:
                        summary_key = f"{st.session_state.selected_user_id}_{date}"
                        if st.button(f"📊 Summary", key=f"summary_{summary_key}", type="primary"):
                            with st.spinner("🤖 Generating summary..."):
                                summary = generate_conversation_summary(daily_convs, selected_user['name'], date)
                                st.session_state.conversation_summaries[summary_key] = summary
                                st.rerun()
                    
                    if summary_key in st.session_state.conversation_summaries:
                        st.markdown(f"""
                        <div class="ai-summary">
                            <div class="summary-header">🤖 AI Summary for {date}</div>
                            <div class="summary-content">{st.session_state.conversation_summaries[summary_key]}</div>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        if st.button(f"❌ Close Summary", key=f"close_summary_{summary_key}"):
                            del st.session_state.conversation_summaries[summary_key]
                            st.rerun()
                    
                    st.markdown('</div>', unsafe_allow_html=True)
            else:
                st.markdown("""
                <div class="info-card">
                    <h3>💬 No Conversations</h3>
                    <p>This user hasn't had any conversations yet.</p>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="info-card">
                <h3>👈 Select a User</h3>
                <p>Click on a user from the left panel to view their complete conversation history.</p>
            </div>
            """, unsafe_allow_html=True)

def render_sources():
    """Data sources management - KEEP EXACTLY AS IS"""
    st.markdown("""
    <div class="admin-header">
        <h1>📚 Knowledge Sources</h1>
        <p>Monitor AI knowledge base and data sources</p>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown('<div class="section-header">📁 Document Library</div>', unsafe_allow_html=True)
        
        if os.path.exists("data"):
            docs = []
            for filename in os.listdir("data"):
                if filename.lower().endswith(('.pdf', '.docx', '.txt')):
                    size = os.path.getsize(os.path.join("data", filename)) / 1024
                    docs.append({
                        "📄 File": filename,
                        "Type": filename.split('.')[-1].upper(),
                        "Size (KB)": f"{size:.1f}",
                        "Status": "✅ Active"
                    })
            
            if docs:
                st.dataframe(pd.DataFrame(docs), use_container_width=True)
                st.metric("Total Documents", len(docs))
            else:
                st.markdown("""
                <div class="info-card">
                    <h3>📂 No Documents</h3>
                    <p>Add PDF, DOCX, or TXT files to the 'data' folder to enhance the knowledge base.</p>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.warning("⚠️ Data folder not found")
    
    with col2:
        st.markdown('<div class="section-header">🌐 Web Sources</div>', unsafe_allow_html=True)
        
        sources = [
            "🔗 TCS Automotive AWS Services",
            "🔗 TCS Mobility Suite Solutions", 
            "🔗 TCS Software-Defined Vehicles",
            "🔗 TCS Data Analytics Platform",
            "🔗 TCS Vehicle Innovation Guide"
        ]
        
        for source in sources:
            st.markdown(f"**{source}**")
        
        st.markdown("---")
        st.markdown("### ⚙️ System Status")
        
        vectorstore_status = "✅ Online" if os.path.exists("tcs_automotive_vectorstore") else "❌ Offline"
        st.markdown(f"**Vector Database:** {vectorstore_status}")
        st.markdown(f"**Web Sources:** {len(sources)} active")
        st.markdown(f"**Last Updated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        
        if st.button("🔄 Refresh Knowledge Base", type="primary"):
            with st.spinner("Updating knowledge base..."):
                try:
                    from chatbot_logic import build_vectorstore
                    build_vectorstore()
                    st.success("✅ Knowledge base updated successfully!")
                except Exception as e:
                    st.error(f"❌ Update failed: {str(e)}")

def main():
    """Main admin application"""
    if not st.session_state.admin_authenticated:
        admin_login()
    else:
        # Enhanced sidebar
        with st.sidebar:
            st.markdown("""
            <div class="sidebar-header">
                <h3>⚙️ AlphaTech Admin</h3>
                <p>System Control Panel</p>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown(f"**👋 Welcome, {st.session_state.admin_user}**")
            st.markdown("---")
            
            page = st.radio("🧭 Navigation", [
                "👥 Users",
                "💬 Smart Chats",
                "📚 Sources"
            ])
            
            # Enhanced stats section
            user_data = load_user_data()
            chat_logs = load_chat_logs()
            
            st.markdown("""
            <div class="sidebar-section">
                <h4>📊 System Statistics</h4>
            """, unsafe_allow_html=True)
            
            total_users = len(user_data.get("users", {}))
            total_chats = len(chat_logs)
            today_chats = len([log for log in chat_logs if log.get('timestamp', '')[:10] == datetime.now().strftime('%Y-%m-%d')])
            
            st.markdown(f"""
                <div class="sidebar-stat">
                    <span class="stat-label">Total Users</span>
                    <span class="stat-value">{total_users}</span>
                </div>
                <div class="sidebar-stat">
                    <span class="stat-label">Total Chats</span>
                    <span class="stat-value">{total_chats}</span>
                </div>
                <div class="sidebar-stat">
                    <span class="stat-label">Today's Activity</span>
                    <span class="stat-value">{today_chats}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # System status section
            st.markdown("""
            <div class="sidebar-section">
                <h4>⚙️ System Status</h4>
            """, unsafe_allow_html=True)
            
            vectorstore_status = "Online" if os.path.exists("tcs_automotive_vectorstore") else "Offline"
            user_db_status = "Online" if os.path.exists(USER_DB_FILE) else "Offline"
            
            st.markdown(f"""
                <div class="sidebar-stat">
                    <span class="stat-label">Vector Database</span>
                    <span class="stat-value">{'✅' if vectorstore_status == 'Online' else '❌'} {vectorstore_status}</span>
                </div>
                <div class="sidebar-stat">
                    <span class="stat-label">User Database</span>
                    <span class="stat-value">{'✅' if user_db_status == 'Online' else '❌'} {user_db_status}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("---")
            
            if st.button("🔄 Clear Selection", use_container_width=True):
                st.session_state.selected_user_id = None
                st.session_state.conversation_summaries = {}
                st.session_state.user_summaries = {}
                st.rerun()
            
            if st.button("🚪 Logout", use_container_width=True):
                st.session_state.admin_authenticated = False
                st.session_state.admin_user = None
                st.session_state.selected_user_id = None
                st.session_state.conversation_summaries = {}
                st.session_state.user_summaries = {}
                st.rerun()
        
        # Render selected page
        if page == "👥 Users":
            render_enhanced_users()
        elif page == "💬 Smart Chats":
            render_smart_chats()
        elif page == "📚 Sources":
            render_sources()

if __name__ == "__main__":
    main()
