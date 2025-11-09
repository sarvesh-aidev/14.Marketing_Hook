#!/usr/bin/env python3
"""
TCS Marketing Hook AI - Admin Panel
Advanced administrative dashboard for monitoring, analytics, and management
"""

import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import time
import hashlib
from collections import defaultdict, Counter
import re

# Import existing logic
from chatbot_logic import (
    AuthManager, SessionManager, get_embedding_model,
    build_vectorstore, gemini_reply, configure_gemini
)

# Configure Streamlit page
st.set_page_config(
    page_title="TCS AI - Admin Panel",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Force sidebar to always be visible and functional
st.markdown("""
<style>
    /* Force sidebar to always be visible and expanded */
    section[data-testid="stSidebar"] {
        display: block !important;
        visibility: visible !important;
        opacity: 1 !important;
        width: 21rem !important;
        min-width: 21rem !important;
        max-width: 21rem !important;
        position: relative !important;
        background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%) !important;
        z-index: 999 !important;
        pointer-events: auto !important;
        transform: translateX(0px) !important;
    }

    /* Force sidebar content to be visible and interactive */
    section[data-testid="stSidebar"] > div {
        display: block !important;
        visibility: visible !important;
        pointer-events: auto !important;
        width: 100% !important;
        opacity: 1 !important;
    }

    /* Hide the collapse button completely */
    [data-testid="collapsedControl"] {
        display: none !important;
        visibility: hidden !important;
    }

    /* Hide any sidebar toggle arrows */
    section[data-testid="stSidebar"] button[kind="header"] {
        display: none !important;
    }

    /* Remove arrow from sidebar header */
    section[data-testid="stSidebar"] .css-1vbkxwb {
        display: none !important;
    }

    /* Hide any remaining toggle elements */
    [data-testid="stSidebar"] [data-testid="baseButton-header"] {
        display: none !important;
    }

    /* Force all sidebar elements to be interactive */
    section[data-testid="stSidebar"] .stSelectbox,
    section[data-testid="stSidebar"] .stButton,
    section[data-testid="stSidebar"] select,
    section[data-testid="stSidebar"] button,
    section[data-testid="stSidebar"] input {
        pointer-events: auto !important;
        opacity: 1 !important;
        display: block !important;
        visibility: visible !important;
    }

    /* Override any collapsed state classes */
    .css-1d391kg {
        display: block !important;
        visibility: visible !important;
        width: 21rem !important;
        min-width: 21rem !important;
        transform: translateX(0px) !important;
        pointer-events: auto !important;
        background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%) !important;
    }

    /* Prevent any hiding mechanisms */
    .css-1lcbmhc {
        display: block !important;
        visibility: visible !important;
        pointer-events: auto !important;
    }

    /* Adjust main content for fixed sidebar */
    .main .block-container {
        padding-left: 2rem !important;
        max-width: calc(100% - 21rem) !important;
        margin-left: 0 !important;
    }

    /* Force sidebar to override any Streamlit state changes */
    [data-testid="stSidebar"][aria-expanded="false"] {
        display: block !important;
        visibility: visible !important;
        width: 21rem !important;
        transform: translateX(0px) !important;
    }
</style>
""", unsafe_allow_html=True)

# Admin credentials (in production, use secure authentication)
ADMIN_CREDENTIALS = {
    "admin": "admin123",  # Change this in production
    "manager": "manager123"
}

# Custom CSS for Admin Panel
st.markdown("""
<style>
/* Import Google Fonts */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* Global Styles */
.main {
    font-family: 'Inter', sans-serif;
}

/* Dark admin theme */
:root {
    --admin-primary: #1a1a2e;
    --admin-secondary: #16213e;
    --admin-accent: #e94560;
    --admin-success: #0f3460;
    --admin-warning: #f39c12;
    --admin-info: #3498db;
    --admin-text: #ffffff;
    --admin-text-muted: #94a3b8;
    --admin-border: rgba(255, 255, 255, 0.1);
}

/* Main container */
.stApp {
    background: linear-gradient(135deg, var(--admin-primary) 0%, var(--admin-secondary) 100%);
    color: var(--admin-text);
}

/* Header styling */
.admin-header {
    background: linear-gradient(135deg, var(--admin-accent), #c73650);
    color: white;
    padding: 1.5rem;
    border-radius: 10px;
    margin-bottom: 2rem;
    text-align: center;
    box-shadow: 0 4px 15px rgba(233, 69, 96, 0.3);
}

.admin-title {
    font-size: 2.2rem;
    font-weight: 700;
    margin-bottom: 0.5rem;
}

.admin-subtitle {
    font-size: 1rem;
    opacity: 0.9;
}

/* Metric cards */
.metric-card {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid var(--admin-border);
    border-radius: 12px;
    padding: 1.5rem;
    margin: 1rem 0;
    backdrop-filter: blur(10px);
    transition: transform 0.2s ease;
}

.metric-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(0, 0, 0, 0.2);
}

.metric-value {
    font-size: 2.5rem;
    font-weight: 700;
    color: var(--admin-accent);
    margin-bottom: 0.5rem;
}

.metric-label {
    font-size: 0.9rem;
    color: var(--admin-text-muted);
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

/* Table styling */
.dataframe {
    background: rgba(255, 255, 255, 0.05);
    border-radius: 10px;
    backdrop-filter: blur(10px);
}

/* Button styling */
.stButton > button {
    background: linear-gradient(45deg, var(--admin-accent), #c73650);
    color: white;
    border: none;
    border-radius: 8px;
    padding: 0.5rem 1rem;
    font-weight: 600;
    transition: all 0.3s ease;
}

.stButton > button:hover {
    background: linear-gradient(45deg, #c73650, var(--admin-accent));
    transform: translateY(-1px);
    box-shadow: 0 5px 15px rgba(233, 69, 96, 0.4);
}

/* Sidebar styling */
.css-1d391kg {
    background: linear-gradient(180deg, var(--admin-primary), var(--admin-secondary));
}

/* Success/Warning/Error messages */
.success-box {
    background: rgba(15, 52, 96, 0.3);
    border: 1px solid #0f3460;
    color: #5dade2;
    padding: 1rem;
    border-radius: 8px;
    margin: 1rem 0;
}

.warning-box {
    background: rgba(243, 156, 18, 0.2);
    border: 1px solid #f39c12;
    color: #f39c12;
    padding: 1rem;
    border-radius: 8px;
    margin: 1rem 0;
}

.error-box {
    background: rgba(233, 69, 96, 0.2);
    border: 1px solid var(--admin-accent);
    color: var(--admin-accent);
    padding: 1rem;
    border-radius: 8px;
    margin: 1rem 0;
}

/* Chat log styling */
.chat-log-item {
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid var(--admin-border);
    border-radius: 8px;
    padding: 1rem;
    margin: 0.5rem 0;
    transition: all 0.2s ease;
}

.chat-log-item:hover {
    background: rgba(255, 255, 255, 0.08);
    border-color: var(--admin-accent);
}

.user-message {
    color: #5dade2;
    font-weight: 500;
}

.assistant-message {
    color: #58d68d;
    font-weight: 500;
}

/* Hide Streamlit elements */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header {visibility: hidden;}
.stDeployButton {display: none;}

/* Loading animation */
.loading-spinner {
    border: 3px solid rgba(233, 69, 96, 0.3);
    border-radius: 50%;
    border-top: 3px solid var(--admin-accent);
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

# Initialize session state for admin
if 'admin_authenticated' not in st.session_state:
    st.session_state.admin_authenticated = False
if 'admin_user' not in st.session_state:
    st.session_state.admin_user = None

# Helper functions
def load_chat_logs():
    """Load chat logs from file"""
    logs = []
    log_file = "logs/chat_logs.jsonl"
    if os.path.exists(log_file):
        with open(log_file, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    logs.append(json.loads(line.strip()))
                except:
                    continue
    return logs

def load_sessions():
    """Load all chat sessions"""
    sessions_file = "logs/chat_sessions.json"
    if os.path.exists(sessions_file):
        with open(sessions_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def load_users():
    """Load user database"""
    users_file = "users_db.json"
    if os.path.exists(users_file):
        with open(users_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def generate_summary(session_messages, user_name, session_id):
    """Generate comprehensive AI summary of chat session"""
    if not session_messages:
        return "No messages in this session."

    # Prepare full conversation text without truncation
    conversation = []
    user_messages = []
    assistant_messages = []

    for msg in session_messages:
        role = msg.get('role', 'unknown')
        content = msg.get('content', '')
        timestamp = msg.get('timestamp', '')

        # Keep full content for better analysis
        conversation.append(f"**{role.title()}** [{timestamp[:16] if timestamp else 'No timestamp'}]: {content}")

        if role == 'user':
            user_messages.append(content)
        elif role == 'assistant':
            assistant_messages.append(content)

    conv_text = "\n\n".join(conversation)

    # Enhanced summary prompt for comprehensive analysis
    prompt = f"""
    You are a senior TCS business analyst conducting a comprehensive review of a client consultation session.
    Provide an extremely detailed and professional business analysis report.

    **SESSION OVERVIEW:**
    - Client: {user_name}
    - Session ID: {session_id}
    - Total Messages: {len(session_messages)}
    - User Messages: {len(user_messages)}
    - Consultant Responses: {len(assistant_messages)}

    **FULL CONVERSATION TRANSCRIPT:**
    {conv_text}

    **REQUIRED COMPREHENSIVE ANALYSIS:**

    ## 📋 EXECUTIVE SUMMARY
    Provide a detailed 4-5 sentence executive overview of the entire consultation, highlighting the client's primary objectives, key challenges discussed, and overall engagement value.

    ## 🎯 CLIENT PROFILE & CONTEXT ANALYSIS
    - Industry/business context (if mentioned)
    - Company size/type indicators
    - Current technology landscape
    - Strategic priorities and business drivers
    - Level of digital maturity indicated

    ## 💼 BUSINESS CHALLENGES & PAIN POINTS IDENTIFIED
    Provide detailed analysis of:
    - Primary business challenges mentioned
    - Technical/operational pain points
    - Strategic gaps or limitations
    - Competitive pressures or market challenges
    - Resource or capability constraints
    - Timeline pressures or urgency indicators

    ## 🚀 TCS SOLUTIONS & RECOMMENDATIONS PRESENTED
    Detailed breakdown of:
    - Specific TCS services recommended
    - Technology solutions proposed
    - Implementation approaches suggested
    - Methodologies and frameworks mentioned
    - Case studies or success stories referenced
    - Differentiators and competitive advantages highlighted

    ## 💰 BUSINESS VALUE & ROI ANALYSIS
    Comprehensive analysis of:
    - Quantitative benefits mentioned (cost savings, efficiency gains, revenue impact)
    - Qualitative benefits discussed (competitive advantage, innovation, scalability)
    - Risk mitigation value
    - Strategic transformation impact
    - Long-term business value propositions

    ## 🔍 ENGAGEMENT QUALITY & CLIENT INTEREST ASSESSMENT
    - Level of client engagement (questions asked, depth of discussion)
    - Interest indicators (follow-up questions, implementation inquiries)
    - Decision-making stage assessment
    - Budget/timeline discussion indicators
    - Technical depth of questions

    ## 📊 CONVERSATION FLOW & TOPIC PROGRESSION
    - How the conversation evolved
    - Key turning points or moments of high engagement
    - Topics that generated most interest
    - Areas where client needed more clarification

    ## 🎯 LEAD QUALIFICATION ANALYSIS
    - Sales readiness indicators (1-10 scale with detailed reasoning)
    - Budget discussion signals
    - Timeline sensitivity
    - Decision-making authority indicators
    - Implementation readiness

    ## 📈 OPPORTUNITY ASSESSMENT
    - Deal size potential (based on discussion scope)
    - Implementation timeline indicators
    - Service mix opportunities (consulting, technology, support)
    - Cross-selling/upselling potential
    - Strategic account potential

    ## 🔄 RECOMMENDED FOLLOW-UP ACTIONS
    Specific, actionable next steps:
    - Immediate follow-up actions (within 24-48 hours)
    - Medium-term engagement strategies (1-2 weeks)
    - Long-term relationship building activities
    - Specific resources to share (case studies, whitepapers, demos)
    - Key stakeholders to involve in future discussions

    ## ⚠️ RISK FACTORS & CONSIDERATIONS
    - Potential objections or concerns identified
    - Competitive threats or alternative solutions mentioned
    - Implementation challenges anticipated
    - Change management considerations

    ## 📋 MARKETING INSIGHTS & INTELLIGENCE
    - Valuable market intelligence gathered
    - Industry trends or challenges mentioned
    - Competitor mentions or comparisons
    - Technology preferences or constraints
    - Procurement or vendor selection process insights

    **ANALYSIS REQUIREMENTS:**
    - Provide specific quotes from the conversation where relevant
    - Use bullet points and structured formatting for clarity
    - Include confidence levels for assessments where appropriate
    - Highlight any red flags or exceptional opportunities
    - Make specific, actionable recommendations
    - Ensure analysis is thorough and professional (minimum 1000 words)

    Format the response with clear headers, bullet points, and professional business language suitable for executive review.
    """

    try:
        if configure_gemini():
            summary = gemini_reply(prompt)

            # If summary seems too short, request expansion
            if len(summary) < 800:  # If less than 800 characters, ask for more detail
                expansion_prompt = f"""
                The previous summary was too brief. Please expand the analysis with much more detail:

                Previous Summary: {summary}

                Original Conversation: {conv_text}

                Please provide a comprehensive expansion with:
                - More detailed analysis in each section
                - Specific examples and quotes from the conversation
                - Deeper business insights and implications
                - More thorough recommendations and next steps
                - Professional formatting with clear sections

                Aim for a comprehensive business report of at least 1500 words.
                """
                expanded_summary = gemini_reply(expansion_prompt)
                return expanded_summary

            return summary
        else:
            return "AI summary unavailable - Gemini API not configured."
    except Exception as e:
        return f"Error generating summary: {str(e)}"

def generate_short_summary(session_messages, user_name, session_id):
    """Generate short summary for dashboard display"""
    if not session_messages:
        return "No messages in this session."

    # Prepare conversation overview
    user_messages = [msg for msg in session_messages if msg.get('role') == 'user']
    assistant_messages = [msg for msg in session_messages if msg.get('role') == 'assistant']

    # Get first few messages for context
    recent_context = ""
    for msg in session_messages[:4]:  # First 4 messages
        role = msg.get('role', 'unknown')
        content = msg.get('content', '')[:150]  # Limit to 150 chars
        recent_context += f"{role.title()}: {content}...\n"

    # Create short summary prompt
    prompt = f"""
    Provide a brief 3-4 sentence summary of this chat session for dashboard display.

    Session: {user_name} | {session_id} | {len(session_messages)} messages

    Recent conversation:
    {recent_context}

    Provide ONLY:
    1. One sentence about the main topic/problem discussed
    2. One sentence about TCS solutions mentioned
    3. One sentence about client interest level and next steps
    4. Lead score (Hot/Warm/Cold)

    Format: Keep it under 200 words, professional and concise.
    """

    try:
        if configure_gemini():
            summary = gemini_reply(prompt)
            return summary
        else:
            return f"Session with {user_name}: {len(user_messages)} user messages, {len(assistant_messages)} responses. API unavailable for detailed summary."
    except Exception as e:
        return f"Session with {user_name}: {len(user_messages)} user messages, {len(assistant_messages)} responses. Summary error: {str(e)}"

def calculate_engagement_metrics(logs):
    """Calculate user engagement metrics"""
    metrics = {
        'total_users': len(set(log['user'] for log in logs)),
        'total_messages': len(logs),
        'total_sessions': 0,
        'avg_session_length': 0,
        'top_users': [],
        'peak_hours': [],
        'common_topics': []
    }

    # Calculate sessions
    sessions = load_sessions()
    total_sessions = sum(len(user_sessions) for user_sessions in sessions.values())
    metrics['total_sessions'] = total_sessions

    # User activity
    user_activity = Counter(log['user'] for log in logs)
    metrics['top_users'] = user_activity.most_common(5)

    # Peak hours
    hours = [datetime.fromisoformat(log['time']).hour for log in logs if 'time' in log]
    hour_counts = Counter(hours)
    metrics['peak_hours'] = hour_counts.most_common(3)

    # Common topics (simple keyword extraction)
    all_content = ' '.join(log.get('content', '') for log in logs if log.get('role') == 'user')
    words = re.findall(r'\b\w+\b', all_content.lower())
    common_words = [word for word in words if len(word) > 3 and word not in ['that', 'this', 'with', 'have', 'they', 'what', 'when', 'where']]
    metrics['common_topics'] = Counter(common_words).most_common(10)

    return metrics

def show_message(message, type="info"):
    """Show styled messages"""
    if type == "success":
        st.markdown(f'<div class="success-box">✅ {message}</div>', unsafe_allow_html=True)
    elif type == "error":
        st.markdown(f'<div class="error-box">❌ {message}</div>', unsafe_allow_html=True)
    elif type == "warning":
        st.markdown(f'<div class="warning-box">⚠️ {message}</div>', unsafe_allow_html=True)
    else:
        st.info(message)

def admin_login():
    """Admin login interface"""
    st.markdown("""
    <div class="admin-header">
        <h1 class="admin-title">⚙️ TCS AI Admin Panel</h1>
        <p class="admin-subtitle">Administrative Dashboard for Marketing Analytics & Management</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.subheader("🔐 Admin Authentication")

        with st.form("admin_login"):
            username = st.text_input("👤 Username", placeholder="Enter admin username")
            password = st.text_input("🔒 Password", type="password", placeholder="Enter admin password")

            login_btn = st.form_submit_button("Login to Admin Panel", use_container_width=True)

            if login_btn:
                if username in ADMIN_CREDENTIALS and ADMIN_CREDENTIALS[username] == password:
                    st.session_state.admin_authenticated = True
                    st.session_state.admin_user = username
                    show_message(f"Welcome {username}! Access granted.", "success")
                    time.sleep(1)
                    st.rerun()
                else:
                    show_message("Invalid credentials. Access denied.", "error")

        st.markdown('</div>', unsafe_allow_html=True)

        # Quick info
        st.markdown("""
        <div class="warning-box">
        <strong>Default Credentials:</strong><br>
        Username: admin | Password: admin123<br>
        Username: manager | Password: manager123
        </div>
        """, unsafe_allow_html=True)

def main_admin_panel():
    """Main admin panel interface"""
    # Header
    st.markdown(f"""
    <div class="admin-header">
        <h1 class="admin-title">⚙️ TCS AI Admin Panel</h1>
        <p class="admin-subtitle">Welcome {st.session_state.admin_user} | Advanced Analytics & Management Dashboard</p>
    </div>
    """, unsafe_allow_html=True)

    # Sidebar navigation
    with st.sidebar:
        st.markdown("### 📊 Navigation")

        page = st.selectbox(
            "Select Dashboard",
            [
                "📈 Analytics Overview",
                "👥 User Management",
                "📄 Summary Viewer",
                "🧹 System Cleanup",
                "📤 Data Export"
            ]
        )

        st.markdown("---")

        # Quick stats
        logs = load_chat_logs()
        sessions = load_sessions()
        users = load_users()

        st.markdown("### 📊 Quick Stats")
        st.metric("Total Users", len(users))
        st.metric("Total Messages", len(logs))
        st.metric("Active Sessions", sum(len(user_sessions) for user_sessions in sessions.values()))

        st.markdown("---")

        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.admin_authenticated = False
            st.session_state.admin_user = None
            st.rerun()

    # Main content based on selected page
    if page == "📈 Analytics Overview":
        show_analytics_overview()
    elif page == "👥 User Management":
        show_user_management()
    elif page == "📄 Summary Viewer":
        show_summary_viewer()
    elif page == "🧹 System Cleanup":
        show_system_cleanup()
    elif page == "📤 Data Export":
        show_data_export()

def show_analytics_overview():
    """Optimized analytics overview dashboard"""
    st.header("📈 Analytics Overview")

    # Load data
    logs = load_chat_logs()
    sessions = load_sessions()
    users = load_users()

    # Calculate key metrics
    total_sessions = sum(len(user_sessions) for user_sessions in sessions.values())
    user_messages = [log for log in logs if log.get('role') == 'user']
    assistant_messages = [log for log in logs if log.get('role') == 'assistant']

    # Key metrics row
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("👥 Total Users", len(users))

    with col2:
        st.metric("💬 Total Messages", len(logs))

    with col3:
        st.metric("📋 Chat Sessions", total_sessions)

    with col4:
        avg_msgs = len(logs) // max(len(users), 1) if users else 0
        st.metric("📊 Avg Msgs/User", avg_msgs)

    st.markdown("---")

    # Engagement metrics
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📈 Engagement Metrics")

        # User activity breakdown
        user_activity = {}
        for log in logs:
            user = log.get('user', 'Unknown')
            user_activity[user] = user_activity.get(user, 0) + 1

        if user_activity:
            top_users = sorted(user_activity.items(), key=lambda x: x[1], reverse=True)[:5]

            st.write("**Most Active Users:**")
            for i, (user, count) in enumerate(top_users, 1):
                st.write(f"{i}. **{user}** - {count} messages")

    with col2:
        st.subheader("📊 System Health")

        # System health indicators
        health_metrics = []

        if len(logs) > 100:
            health_metrics.append("✅ Good message volume")
        else:
            health_metrics.append("🟡 Low message volume")

        if len(users) > 3:
            health_metrics.append("✅ Active user base")
        else:
            health_metrics.append("🟡 Limited user base")

        if total_sessions > 10:
            health_metrics.append("✅ Good session activity")
        else:
            health_metrics.append("🟡 Low session activity")

        # File sizes
        try:
            log_size = os.path.getsize("logs/chat_logs.jsonl") / (1024*1024)
            if log_size < 10:
                health_metrics.append("✅ Optimal file size")
            else:
                health_metrics.append("🟡 Large log files")
        except:
            health_metrics.append("⚠️ Cannot check file size")

        for metric in health_metrics:
            st.write(metric)

    # Usage trends
    if logs:
        st.markdown("---")
        st.subheader("📅 Usage Trends")

        # Daily activity (last 7 days)
        from datetime import datetime, timedelta

        daily_counts = {}
        for log in logs:
            try:
                log_date = datetime.fromisoformat(log.get('time', '')).date()
                daily_counts[log_date] = daily_counts.get(log_date, 0) + 1
            except:
                continue

        if daily_counts:
            # Get last 7 days
            today = datetime.now().date()
            last_7_days = [today - timedelta(days=i) for i in range(6, -1, -1)]

            daily_data = []
            for date in last_7_days:
                count = daily_counts.get(date, 0)
                daily_data.append({'Date': date.strftime('%m/%d'), 'Messages': count})

            if daily_data:
                df_daily = pd.DataFrame(daily_data)
                fig = px.bar(df_daily, x='Date', y='Messages',
                           title="Messages per Day (Last 7 Days)",
                           color='Messages',
                           color_continuous_scale='Blues')
                fig.update_layout(
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                    font_color='white'
                )
                st.plotly_chart(fig, use_container_width=True)

        # Quick insights
        st.markdown("---")
        st.subheader("💡 Quick Insights")

        insights = []

        if user_messages and assistant_messages:
            response_ratio = len(assistant_messages) / len(user_messages)
            if response_ratio > 0.9:
                insights.append("✅ Good AI response rate")
            else:
                insights.append("🟡 Some messages may not have responses")

        if user_activity:
            max_user_msgs = max(user_activity.values())
            if max_user_msgs > 20:
                insights.append("🔥 Highly engaged users detected")
            elif max_user_msgs > 10:
                insights.append("📈 Good user engagement")
            else:
                insights.append("📉 Limited user engagement")

        if total_sessions and len(users):
            sessions_per_user = total_sessions / len(users)
            if sessions_per_user > 2:
                insights.append("🔄 Users creating multiple sessions")
            else:
                insights.append("📱 Single session per user pattern")

        for insight in insights:
            st.write(insight)

def show_user_management():
    """Optimized user management interface"""
    st.header("👥 User Management")

    users = load_users()
    logs = load_chat_logs()
    sessions = load_sessions()

    if not users:
        show_message("No users found in the system.", "warning")
        return

    # User statistics
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("👥 Total Users", len(users))

    with col2:
        try:
            recent_users = [u for u in users.values() if 'created' in u and
                           datetime.fromisoformat(u['created']) > datetime.now() - timedelta(days=7)]
            st.metric("📅 New Users (7 days)", len(recent_users))
        except:
            st.metric("📅 New Users (7 days)", "N/A")

    with col3:
        # Calculate users with sessions
        active_users = len([u for u in users.keys() if u in sessions])
        st.metric("💬 Users with Sessions", active_users)

    st.markdown("---")

    # User directory with enhanced information
    st.subheader("📋 User Directory")

    # Create enhanced user data
    user_data = []
    for username, user_info in users.items():
        # Get user activity
        user_logs = [log for log in logs if log.get('user') == username]
        user_sessions_count = len(sessions.get(username, {}))

        # Get last activity
        last_activity = "Never"
        if user_logs:
            try:
                latest_log = max(user_logs, key=lambda x: x.get('time', ''))
                last_activity = latest_log.get('time', 'Unknown')[:10]
            except:
                last_activity = "Unknown"

        user_data.append({
            'Username': username,
            'Name': user_info.get('name', 'N/A'),
            'Email': user_info.get('email', 'N/A'),
            'Created': user_info.get('created', 'N/A')[:10] if user_info.get('created') else 'N/A',
            'Messages': len(user_logs),
            'Sessions': user_sessions_count,
            'Last Activity': last_activity
        })

    if user_data:
        df = pd.DataFrame(user_data)
        st.dataframe(df, use_container_width=True)

        st.markdown("---")

        # Enhanced user actions
        st.subheader("🔍 User Details")

        selected_user = st.selectbox("Select User for Details", list(users.keys()))

        if selected_user:
            user_info = users[selected_user]
            user_logs = [log for log in logs if log.get('user') == selected_user]
            user_sessions = sessions.get(selected_user, {})

            # User overview
            col1, col2 = st.columns([2, 1])

            with col1:
                st.write("**User Information:**")
                st.write(f"• **Username:** {selected_user}")
                st.write(f"• **Name:** {user_info.get('name', 'N/A')}")
                st.write(f"• **Email:** {user_info.get('email', 'N/A')}")
                st.write(f"• **Created:** {user_info.get('created', 'N/A')[:16] if user_info.get('created') else 'N/A'}")

                st.write("**Activity Summary:**")
                st.write(f"• **Total Messages:** {len(user_logs)}")
                st.write(f"• **Total Sessions:** {len(user_sessions)}")

                # User messages
                user_messages = [log for log in user_logs if log.get('role') == 'user']
                assistant_messages = [log for log in user_logs if log.get('role') == 'assistant']
                st.write(f"• **User Messages:** {len(user_messages)}")
                st.write(f"• **AI Responses:** {len(assistant_messages)}")

            with col2:
                st.write("**Quick Actions:**")

                # Show recent activity
                if st.button(f"📊 Show Recent Activity", key=f"activity_{selected_user}"):
                    st.write("**Recent Messages (Last 5):**")
                    recent_logs = sorted(user_logs, key=lambda x: x.get('time', ''), reverse=True)[:5]

                    for i, log in enumerate(recent_logs, 1):
                        role = log.get('role', 'unknown')
                        content = log.get('content', '')[:100]
                        timestamp = log.get('time', 'No timestamp')[:16]
                        role_emoji = "👤" if role == "user" else "🤖"

                        st.write(f"{i}. {role_emoji} **{role.title()}** ({timestamp})")
                        st.write(f"   _{content}{'...' if len(log.get('content', '')) > 100 else ''}_")

                # Show sessions
                if st.button(f"💬 Show Sessions", key=f"sessions_{selected_user}"):
                    if user_sessions:
                        st.write("**User Sessions:**")
                        for session_id, session_data in user_sessions.items():
                            msg_count = len(session_data.get('messages', []))
                            created = session_data.get('created', 'Unknown')[:16]
                            st.write(f"• **Session {session_id}:** {msg_count} messages (Created: {created})")
                    else:
                        st.write("No sessions found for this user.")

                # Export user data
                if st.button(f"📥 Export Data", key=f"export_{selected_user}"):
                    user_export = {
                        'user_info': user_info,
                        'logs': user_logs,
                        'sessions': user_sessions,
                        'summary': {
                            'total_messages': len(user_logs),
                            'total_sessions': len(user_sessions),
                            'user_messages': len(user_messages),
                            'assistant_messages': len(assistant_messages)
                        }
                    }

                    export_json = json.dumps(user_export, indent=2, default=str)
                    st.download_button(
                        label=f"💾 Download {selected_user} Data",
                        data=export_json,
                        file_name=f"user_data_{selected_user}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                        mime="application/json"
                    )

def show_chat_logs():
    """Chat logs viewer with summary generation"""
    st.header("💬 Chat Logs Viewer")

    logs = load_chat_logs()

    if not logs:
        show_message("No chat logs found.", "warning")
        return

    # Filters
    col1, col2, col3 = st.columns(3)

    with col1:
        users = list(set(log.get('user', 'Unknown') for log in logs))
        selected_user = st.selectbox("Filter by User", ['All'] + users)

    with col2:
        roles = ['All', 'user', 'assistant']
        selected_role = st.selectbox("Filter by Role", roles)

    with col3:
        date_filter = st.date_input("Filter by Date", value=None)

    # Apply filters
    filtered_logs = logs

    if selected_user != 'All':
        filtered_logs = [log for log in filtered_logs if log.get('user') == selected_user]

    if selected_role != 'All':
        filtered_logs = [log for log in filtered_logs if log.get('role') == selected_role]

    if date_filter:
        filtered_logs = [log for log in filtered_logs if
                        log.get('time', '').startswith(str(date_filter))]

    st.write(f"📊 Showing {len(filtered_logs)} messages")

    # Display logs with summary buttons
    for i, log in enumerate(reversed(filtered_logs[-50:])):  # Show latest 50
        timestamp = log.get('time', 'No timestamp')
        user = log.get('user', 'Unknown')
        role = log.get('role', 'unknown')
        content = log.get('content', '')

        with st.expander(f"💬 {user} | {role.title()} | {timestamp[:16]}"):
            role_class = "user-message" if role == 'user' else "assistant-message"
            st.markdown(f'<div class="{role_class}">{content}</div>', unsafe_allow_html=True)

            # Session summary button
            col1, col2 = st.columns([3, 1])
            with col2:
                if st.button(f"📝 Generate Summary", key=f"summary_{i}"):
                    with st.spinner("Generating AI summary..."):
                        # Get session messages for this user
                        sessions = load_sessions()
                        user_sessions = sessions.get(user, {})

                        if user_sessions:
                            # Find most recent session
                            latest_session = max(user_sessions.keys(),
                                                key=lambda x: user_sessions[x].get('updated', ''))
                            session_messages = user_sessions[latest_session].get('messages', [])

                            summary = generate_summary(session_messages, user, latest_session)

                            st.subheader("🤖 AI-Generated Session Summary")
                            st.markdown(summary)
                        else:
                            show_message("No session data found for summary generation.", "warning")

def show_session_manager():
    """Session management interface"""
    st.header("📋 Session Manager")

    sessions = load_sessions()

    if not sessions:
        show_message("No sessions found.", "warning")
        return

    # Session statistics
    total_sessions = sum(len(user_sessions) for user_sessions in sessions.values())
    total_messages = sum(len(session.get('messages', []))
                        for user_sessions in sessions.values()
                        for session in user_sessions.values())

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Sessions", total_sessions)

    with col2:
        st.metric("Total Messages", total_messages)

    with col3:
        avg_msgs = total_messages // max(total_sessions, 1)
        st.metric("Avg Messages/Session", avg_msgs)

    # Session browser
    st.subheader("🔍 Session Browser")

    selected_user = st.selectbox("Select User", list(sessions.keys()))

    if selected_user and selected_user in sessions:
        user_sessions = sessions[selected_user]

        st.write(f"📊 {selected_user} has {len(user_sessions)} sessions")

        for session_id, session_data in user_sessions.items():
            title = session_data.get('title', 'Untitled Session')
            created = session_data.get('created', 'Unknown')[:16]
            updated = session_data.get('updated', 'Unknown')[:16]
            msg_count = len(session_data.get('messages', []))

            with st.expander(f"📁 Session {session_id}: {title[:30]}... | {msg_count} messages"):
                col1, col2 = st.columns([3, 1])

                with col1:
                    st.write(f"**Created:** {created}")
                    st.write(f"**Updated:** {updated}")
                    st.write(f"**Messages:** {msg_count}")

                    # Show recent messages
                    messages = session_data.get('messages', [])
                    if messages:
                        st.write("**Recent Messages:**")
                        for msg in messages[-3:]:  # Show last 3
                            role = msg.get('role', 'unknown')
                            content = msg.get('content', '')[:100]
                            st.write(f"- **{role.title()}:** {content}...")

                with col2:
                    if st.button(f"📝 Summary", key=f"session_summary_{session_id}"):
                        with st.spinner("Generating comprehensive summary..."):
                            summary = generate_summary(
                                session_data.get('messages', []),
                                selected_user,
                                session_id
                            )
                            st.markdown("### 🤖 AI Session Summary")
                            st.markdown(summary)

def show_marketing_analytics():
    """Advanced marketing analytics dashboard"""
    st.header("🎯 Marketing Analytics")

    logs = load_chat_logs()
    sessions = load_sessions()

    # Marketing KPIs
    col1, col2, col3, col4 = st.columns(4)

    # Lead quality analysis
    with col1:
        qualified_leads = len([log for log in logs if any(word in log.get('content', '').lower()
                                                         for word in ['budget', 'timeline', 'implement', 'cost', 'roi'])])
        st.metric("🎯 Qualified Leads", qualified_leads)

    # Engagement depth
    with col2:
        user_messages = [log for log in logs if log.get('role') == 'user']
        avg_engagement = len(user_messages) / max(len(set(log.get('user') for log in user_messages)), 1)
        st.metric("📊 Avg Engagement", f"{avg_engagement:.1f}")

    # Conversion indicators
    with col3:
        conversion_keywords = ['interested', 'proposal', 'demo', 'meeting', 'contact', 'next steps']
        conversions = len([log for log in logs if any(word in log.get('content', '').lower()
                                                     for word in conversion_keywords)])
        st.metric("🎯 Potential Conversions", conversions)

    # Response quality
    with col4:
        ai_responses = [log for log in logs if log.get('role') == 'assistant']
        avg_response_length = sum(len(log.get('content', '')) for log in ai_responses) / max(len(ai_responses), 1)
        st.metric("💬 Avg Response Length", f"{avg_response_length:.0f}")

    # Business Intent Analysis
    st.subheader("🔍 Business Intent Analysis")

    # Analyze user queries for business intent
    user_queries = [log.get('content', '') for log in logs if log.get('role') == 'user']

    intent_categories = {
        'Digital Transformation': ['digital', 'transform', 'modernize', 'digitize'],
        'Cloud Services': ['cloud', 'migration', 'aws', 'azure', 'infrastructure'],
        'AI/ML Solutions': ['ai', 'machine learning', 'artificial intelligence', 'automation'],
        'Data Analytics': ['data', 'analytics', 'insights', 'reporting', 'dashboard'],
        'Consulting': ['consulting', 'advice', 'strategy', 'planning', 'roadmap'],
        'Cost Optimization': ['cost', 'reduce', 'save', 'optimize', 'efficiency']
    }

    intent_counts = {}
    for category, keywords in intent_categories.items():
        count = sum(1 for query in user_queries
                   if any(keyword in query.lower() for keyword in keywords))
        intent_counts[category] = count

    if intent_counts:
        col1, col2 = st.columns(2)

        with col1:
            # Intent distribution pie chart
            df_intent = pd.DataFrame(list(intent_counts.items()), columns=['Intent', 'Count'])
            df_intent = df_intent[df_intent['Count'] > 0]

            if not df_intent.empty:
                fig = px.pie(df_intent, values='Count', names='Intent',
                           title="Business Intent Distribution")
                fig.update_layout(plot_bgcolor='rgba(0,0,0,0)',
                                paper_bgcolor='rgba(0,0,0,0)')
                st.plotly_chart(fig, use_container_width=True)

        with col2:
            # Top business problems
            st.subheader("🎯 Top Business Challenges")
            problem_keywords = ['problem', 'issue', 'challenge', 'difficulty', 'struggling']
            problems = []

            for query in user_queries:
                if any(keyword in query.lower() for keyword in problem_keywords):
                    problems.append(query[:100] + "..." if len(query) > 100 else query)

            for i, problem in enumerate(problems[:5]):
                st.write(f"{i+1}. {problem}")

    # Lead Scoring Matrix
    st.subheader("📊 Lead Scoring Matrix")

    # Calculate lead scores based on engagement patterns
    lead_scores = {}
    for user in set(log.get('user') for log in logs):
        user_logs = [log for log in logs if log.get('user') == user]
        user_messages = [log for log in user_logs if log.get('role') == 'user']

        # Scoring factors
        message_count = len(user_messages)
        avg_message_length = sum(len(log.get('content', '')) for log in user_messages) / max(len(user_messages), 1)
        business_keywords = sum(1 for log in user_messages if any(word in log.get('content', '').lower()
                                                                 for word in ['budget', 'timeline', 'implementation', 'team', 'project']))

        # Calculate score (0-100)
        score = min(100, (message_count * 10) + (avg_message_length / 10) + (business_keywords * 20))
        lead_scores[user] = round(score, 1)

    if lead_scores:
        df_leads = pd.DataFrame(list(lead_scores.items()), columns=['User', 'Lead Score'])
        df_leads = df_leads.sort_values('Lead Score', ascending=False)

        # Color code the scores
        def score_color(score):
            if score >= 70:
                return '🔥 Hot'
            elif score >= 40:
                return '🌡️ Warm'
            else:
                return '❄️ Cold'

        df_leads['Status'] = df_leads['Lead Score'].apply(score_color)
        st.dataframe(df_leads, use_container_width=True)

def show_advanced_reports():
    """Advanced reporting dashboard"""
    st.header("📊 Advanced Reports")

    # Report type selector
    report_type = st.selectbox(
        "Select Report Type",
        [
            "📈 Usage Trends",
            "🎯 Conversion Funnel",
            "💰 ROI Analysis",
            "🔍 Topic Analysis",
            "📋 Performance Metrics"
        ]
    )

    logs = load_chat_logs()
    sessions = load_sessions()

    if report_type == "📈 Usage Trends":
        st.subheader("Usage Trends Over Time")

        # Daily usage trend
        if logs:
            df_logs = pd.DataFrame(logs)
            df_logs['date'] = pd.to_datetime(df_logs['time']).dt.date
            daily_usage = df_logs.groupby('date').size().reset_index(name='messages')

            fig = px.line(daily_usage, x='date', y='messages',
                         title="Daily Message Volume")
            fig.update_layout(plot_bgcolor='rgba(0,0,0,0)',
                            paper_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, use_container_width=True)

    elif report_type == "🎯 Conversion Funnel":
        st.subheader("Conversion Funnel Analysis")

        # Simple funnel metrics
        total_users = len(set(log.get('user') for log in logs))
        engaged_users = len([user for user in set(log.get('user') for log in logs)
                           if len([log for log in logs if log.get('user') == user]) > 3])
        qualified_users = len([user for user in set(log.get('user') for log in logs)
                             if any('budget' in log.get('content', '').lower() or 'timeline' in log.get('content', '').lower()
                                   for log in logs if log.get('user') == user)])

        funnel_data = {
            'Stage': ['Total Visitors', 'Engaged Users', 'Qualified Leads'],
            'Count': [total_users, engaged_users, qualified_users],
            'Conversion Rate': ['100%', f'{(engaged_users/max(total_users,1)*100):.1f}%',
                              f'{(qualified_users/max(total_users,1)*100):.1f}%']
        }

        df_funnel = pd.DataFrame(funnel_data)
        st.dataframe(df_funnel, use_container_width=True)

        # Funnel chart
        fig = px.funnel(df_funnel, x='Count', y='Stage', title="Conversion Funnel")
        fig.update_layout(plot_bgcolor='rgba(0,0,0,0)',
                        paper_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig, use_container_width=True)

    # Add more report types as needed...

def show_system_monitoring():
    """System monitoring dashboard"""
    st.header("⚙️ System Monitoring")

    # System health checks
    col1, col2, col3 = st.columns(3)

    with col1:
        # Check if files exist
        files_status = {
            'Chat Logs': os.path.exists('logs/chat_logs.jsonl'),
            'Sessions': os.path.exists('logs/chat_sessions.json'),
            'Users DB': os.path.exists('users_db.json'),
            'Env File': os.path.exists('.env')
        }

        st.subheader("📁 File System")
        for file, status in files_status.items():
            status_icon = "✅" if status else "❌"
            st.write(f"{status_icon} {file}")

    with col2:
        # API status
        st.subheader("🔌 API Status")
        try:
            gemini_status = configure_gemini()
            st.write(f"{'✅' if gemini_status else '❌'} Gemini API")
        except:
            st.write("❌ Gemini API")

        # Vector store status
        try:
            embedding_model = get_embedding_model()
            st.write("✅ Embedding Model")
        except:
            st.write("❌ Embedding Model")

    with col3:
        # Data statistics
        st.subheader("📊 Data Stats")
        logs = load_chat_logs()
        sessions = load_sessions()
        users = load_users()

        st.write(f"📝 Log Entries: {len(logs)}")
        st.write(f"👥 Users: {len(users)}")
        st.write(f"💬 Sessions: {sum(len(user_sessions) for user_sessions in sessions.values())}")

def show_data_export():
    """Data export functionality"""
    st.header("📤 Data Export")

    export_options = st.multiselect(
        "Select data to export:",
        ["Chat Logs", "User Database", "Sessions", "Analytics Summary"]
    )

    if st.button("📥 Generate Export", use_container_width=True):
        if not export_options:
            show_message("Please select at least one export option.", "warning")
        else:
            export_data = {}

            if "Chat Logs" in export_options:
                export_data['chat_logs'] = load_chat_logs()

            if "User Database" in export_options:
                export_data['users'] = load_users()

            if "Sessions" in export_options:
                export_data['sessions'] = load_sessions()

            if "Analytics Summary" in export_options:
                logs = load_chat_logs()
                export_data['analytics'] = calculate_engagement_metrics(logs)

            # Create downloadable JSON
            export_json = json.dumps(export_data, indent=2, default=str)

            st.download_button(
                label="💾 Download Export",
                data=export_json,
                file_name=f"tcs_ai_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json"
            )

            show_message("Export generated successfully!", "success")

def show_summary_viewer():
    """Summary viewer dashboard with short summaries"""
    st.header("📄 Summary Viewer")

    sessions = load_sessions()

    if not sessions:
        show_message("No sessions found.", "warning")
        return

    # Summary statistics
    total_sessions = sum(len(user_sessions) for user_sessions in sessions.values())
    total_users = len(sessions)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("📊 Total Sessions", total_sessions)

    with col2:
        st.metric("👥 Users with Sessions", total_users)

    with col3:
        avg_sessions = total_sessions // max(total_users, 1)
        st.metric("📈 Avg Sessions/User", avg_sessions)

    # Filters
    st.subheader("🔍 Filters")
    col1, col2 = st.columns(2)

    with col1:
        selected_user = st.selectbox("Filter by User", ['All Users'] + list(sessions.keys()))

    with col2:
        sort_by = st.selectbox("Sort by", ['Most Recent', 'Oldest First', 'Most Messages', 'User Name'])

    # Get all sessions for display
    all_sessions = []
    for username, user_sessions in sessions.items():
        if selected_user == 'All Users' or selected_user == username:
            for session_id, session_data in user_sessions.items():
                session_info = {
                    'username': username,
                    'session_id': session_id,
                    'title': session_data.get('title', 'Untitled'),
                    'created': session_data.get('created', ''),
                    'updated': session_data.get('updated', ''),
                    'message_count': len(session_data.get('messages', [])),
                    'messages': session_data.get('messages', [])
                }
                all_sessions.append(session_info)

    # Sort sessions
    if sort_by == 'Most Recent':
        all_sessions.sort(key=lambda x: x['updated'], reverse=True)
    elif sort_by == 'Oldest First':
        all_sessions.sort(key=lambda x: x['created'])
    elif sort_by == 'Most Messages':
        all_sessions.sort(key=lambda x: x['message_count'], reverse=True)
    elif sort_by == 'User Name':
        all_sessions.sort(key=lambda x: x['username'])

    # Display sessions with short summaries
    st.subheader(f"📋 Session Summaries ({len(all_sessions)} sessions)")

    if not all_sessions:
        st.info("No sessions match the selected filters.")
        return

    # Pagination
    sessions_per_page = 10
    total_pages = (len(all_sessions) + sessions_per_page - 1) // sessions_per_page

    if total_pages > 1:
        page_num = st.selectbox("Page", range(1, total_pages + 1))
        start_idx = (page_num - 1) * sessions_per_page
        end_idx = start_idx + sessions_per_page
        page_sessions = all_sessions[start_idx:end_idx]
    else:
        page_sessions = all_sessions

    # Display session summaries
    for i, session in enumerate(page_sessions):
        with st.expander(f"💬 {session['username']} | Session {session['session_id']} | {session['message_count']} messages | {session['updated'][:16]}"):

            col1, col2 = st.columns([3, 1])

            with col1:
                st.write(f"**Title:** {session['title'][:100]}{'...' if len(session['title']) > 100 else ''}")
                st.write(f"**Created:** {session['created'][:16]}")
                st.write(f"**Last Updated:** {session['updated'][:16]}")
                st.write(f"**Messages:** {session['message_count']}")

                # Quick session preview (first few messages)
                if session['messages']:
                    st.write("**Recent Messages Preview:**")
                    for msg in session['messages'][:3]:  # Show first 3 messages
                        role = msg.get('role', 'unknown')
                        content = msg.get('content', '')[:100]
                        role_emoji = "👤" if role == "user" else "🤖"
                        st.write(f"{role_emoji} **{role.title()}:** {content}{'...' if len(msg.get('content', '')) > 100 else ''}")

            with col2:
                # Generate Short Summary button
                if st.button(f"📝 Short Summary", key=f"short_summary_{session['username']}_{session['session_id']}"):
                    with st.spinner("Generating short summary..."):
                        short_summary = generate_short_summary(
                            session['messages'],
                            session['username'],
                            session['session_id']
                        )

                        st.markdown("### 📄 Quick Summary")
                        st.markdown(short_summary)

                # View Full Details button
                if st.button(f"🔍 Full Details", key=f"full_details_{session['username']}_{session['session_id']}"):
                    st.markdown("### 💬 Full Session Details")

                    for msg in session['messages']:
                        role = msg.get('role', 'unknown')
                        content = msg.get('content', '')
                        timestamp = msg.get('timestamp', '')

                        role_class = "user-message" if role == 'user' else "assistant-message"
                        role_emoji = "👤" if role == "user" else "🤖"

                        st.markdown(f"""
                        <div class="chat-log-item">
                            <strong>{role_emoji} {role.title()}</strong>
                            <small>({timestamp[:16] if timestamp else 'No timestamp'})</small><br>
                            <div class="{role_class}">{content}</div>
                        </div>
                        """, unsafe_allow_html=True)

    # Summary statistics for displayed sessions
    if page_sessions:
        st.markdown("---")
        st.subheader("📊 Page Statistics")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            total_msgs = sum(s['message_count'] for s in page_sessions)
            st.metric("Total Messages", total_msgs)

        with col2:
            avg_msgs = total_msgs // len(page_sessions) if page_sessions else 0
            st.metric("Avg Messages/Session", avg_msgs)

        with col3:
            unique_users = len(set(s['username'] for s in page_sessions))
            st.metric("Unique Users", unique_users)

        with col4:
            if st.button("📄 Generate All Summaries", key="bulk_summary"):
                with st.spinner("Generating summaries for all sessions on this page..."):
                    st.markdown("### 📋 Bulk Session Summaries")

                    for session in page_sessions:
                        summary = generate_short_summary(
                            session['messages'],
                            session['username'],
                            session['session_id']
                        )

                        st.markdown(f"""
                        **{session['username']} | Session {session['session_id']}**

                        {summary}

                        ---
                        """)

def show_system_cleanup():
    """System cleanup and maintenance dashboard"""
    st.header("🧹 System Cleanup & Maintenance")

    # Get current system stats
    logs = load_chat_logs()
    sessions = load_sessions()
    users = load_users()

    # File size calculations
    def get_file_size(filepath):
        try:
            return os.path.getsize(filepath) / (1024 * 1024)  # MB
        except:
            return 0

    log_file_size = get_file_size("logs/chat_logs.jsonl")
    session_file_size = get_file_size("logs/chat_sessions.json")
    users_file_size = get_file_size("users_db.json")

    # Current system overview
    st.subheader("📊 Current System Status")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Chat Logs", f"{len(logs)} entries", f"{log_file_size:.2f} MB")

    with col2:
        total_sessions = sum(len(user_sessions) for user_sessions in sessions.values())
        st.metric("Sessions", f"{total_sessions} sessions", f"{session_file_size:.2f} MB")

    with col3:
        st.metric("Users", f"{len(users)} users", f"{users_file_size:.2f} MB")

    with col4:
        total_size = log_file_size + session_file_size + users_file_size
        st.metric("Total Data", f"{total_size:.2f} MB", "All files")

    st.markdown("---")

    # Cleanup Options
    st.subheader("🗑️ Cleanup Options")

    # WARNING message
    st.markdown("""
    <div class="warning-box">
    <strong>⚠️ WARNING:</strong> These actions are permanent and cannot be undone.
    Make sure to export/backup data before cleaning if needed.
    </div>
    """, unsafe_allow_html=True)

    # Cleanup tabs
    tab1, tab2, tab3, tab4 = st.tabs(["📝 Chat Logs", "💬 Sessions", "🗃️ System Files", "🔧 Advanced"])

    with tab1:
        st.subheader("📝 Chat Logs Cleanup")

        col1, col2 = st.columns(2)

        with col1:
            st.write(f"**Current Status:**")
            st.write(f"• Total log entries: {len(logs)}")
            st.write(f"• File size: {log_file_size:.2f} MB")
            st.write(f"• Location: logs/chat_logs.jsonl")

            if logs:
                oldest_log = min(logs, key=lambda x: x.get('time', ''))
                newest_log = max(logs, key=lambda x: x.get('time', ''))
                st.write(f"• Oldest entry: {oldest_log.get('time', 'Unknown')[:10]}")
                st.write(f"• Newest entry: {newest_log.get('time', 'Unknown')[:10]}")

        with col2:
            st.write("**Cleanup Actions:**")

            # Clear logs older than X days
            days_old = st.selectbox("Clear logs older than:", [7, 14, 30, 60, 90, 180], index=2)

            if st.button(f"🗑️ Clear Logs Older Than {days_old} Days", key="clear_old_logs"):
                if st.session_state.get('confirm_log_cleanup', False):
                    from datetime import datetime, timedelta
                    cutoff_date = datetime.now() - timedelta(days=days_old)

                    filtered_logs = []
                    for log in logs:
                        try:
                            log_date = datetime.fromisoformat(log.get('time', ''))
                            if log_date >= cutoff_date:
                                filtered_logs.append(log)
                        except:
                            filtered_logs.append(log)  # Keep if can't parse date

                    # Write filtered logs back
                    try:
                        with open("logs/chat_logs.jsonl", "w", encoding="utf-8") as f:
                            for log in filtered_logs:
                                f.write(json.dumps(log) + "\n")

                        removed_count = len(logs) - len(filtered_logs)
                        show_message(f"✅ Removed {removed_count} old log entries!", "success")
                        st.session_state['confirm_log_cleanup'] = False
                        st.rerun()
                    except Exception as e:
                        show_message(f"Error cleaning logs: {str(e)}", "error")
                else:
                    st.session_state['confirm_log_cleanup'] = True
                    show_message("Click again to confirm deletion", "warning")

            # Clear all logs
            if st.button("🚨 CLEAR ALL LOGS", key="clear_all_logs"):
                if st.session_state.get('confirm_all_logs', False):
                    try:
                        with open("logs/chat_logs.jsonl", "w") as f:
                            pass  # Empty file
                        show_message("✅ All chat logs cleared!", "success")
                        st.session_state['confirm_all_logs'] = False
                        st.rerun()
                    except Exception as e:
                        show_message(f"Error clearing logs: {str(e)}", "error")
                else:
                    st.session_state['confirm_all_logs'] = True
                    show_message("⚠️ Click again to confirm - THIS WILL DELETE ALL LOGS", "error")

    with tab2:
        st.subheader("💬 Sessions Cleanup")

        col1, col2 = st.columns(2)

        with col1:
            st.write(f"**Current Status:**")
            total_sessions = sum(len(user_sessions) for user_sessions in sessions.values())
            st.write(f"• Total sessions: {total_sessions}")
            st.write(f"• Users with sessions: {len(sessions)}")
            st.write(f"• File size: {session_file_size:.2f} MB")

            # Show session breakdown by user
            if sessions:
                st.write("**Sessions by user:**")
                for username, user_sessions in sessions.items():
                    st.write(f"• {username}: {len(user_sessions)} sessions")

        with col2:
            st.write("**Cleanup Actions:**")

            # Clear empty sessions
            empty_sessions = 0
            for user_sessions in sessions.values():
                for session_data in user_sessions.values():
                    if not session_data.get('messages', []):
                        empty_sessions += 1

            if st.button(f"🗑️ Remove Empty Sessions ({empty_sessions})", key="clear_empty_sessions"):
                if st.session_state.get('confirm_empty_sessions', False):
                    cleaned_sessions = {}
                    removed_count = 0

                    for username, user_sessions in sessions.items():
                        cleaned_sessions[username] = {}
                        for session_id, session_data in user_sessions.items():
                            if session_data.get('messages', []):
                                cleaned_sessions[username][session_id] = session_data
                            else:
                                removed_count += 1

                        # Remove users with no sessions
                        if not cleaned_sessions[username]:
                            del cleaned_sessions[username]

                    try:
                        with open("logs/chat_sessions.json", "w") as f:
                            json.dump(cleaned_sessions, f, indent=2)
                        show_message(f"✅ Removed {removed_count} empty sessions!", "success")
                        st.session_state['confirm_empty_sessions'] = False
                        st.rerun()
                    except Exception as e:
                        show_message(f"Error cleaning sessions: {str(e)}", "error")
                else:
                    st.session_state['confirm_empty_sessions'] = True
                    show_message("Click again to confirm deletion", "warning")

            # Clear sessions for specific user
            if sessions:
                selected_user_cleanup = st.selectbox("Clear sessions for user:", ['Select User'] + list(sessions.keys()))

                if selected_user_cleanup != 'Select User':
                    user_session_count = len(sessions[selected_user_cleanup])
                    if st.button(f"🗑️ Clear {user_session_count} sessions for {selected_user_cleanup}", key="clear_user_sessions"):
                        if st.session_state.get('confirm_user_sessions', False):
                            try:
                                sessions_copy = sessions.copy()
                                del sessions_copy[selected_user_cleanup]

                                with open("logs/chat_sessions.json", "w") as f:
                                    json.dump(sessions_copy, f, indent=2)
                                show_message(f"✅ Cleared all sessions for {selected_user_cleanup}!", "success")
                                st.session_state['confirm_user_sessions'] = False
                                st.rerun()
                            except Exception as e:
                                show_message(f"Error clearing user sessions: {str(e)}", "error")
                        else:
                            st.session_state['confirm_user_sessions'] = True
                            show_message("Click again to confirm deletion", "warning")

    with tab3:
        st.subheader("🗃️ System Files Cleanup")

        # Cache and temporary files
        st.write("**System Files:**")

        # Python cache
        pycache_dirs = []
        for root, dirs, files in os.walk("."):
            if "__pycache__" in dirs:
                pycache_dirs.append(os.path.join(root, "__pycache__"))

        st.write(f"• Python cache directories: {len(pycache_dirs)}")

        if pycache_dirs and st.button("🗑️ Clear Python Cache", key="clear_pycache"):
            import shutil
            try:
                removed_count = 0
                for cache_dir in pycache_dirs:
                    if os.path.exists(cache_dir):
                        shutil.rmtree(cache_dir)
                        removed_count += 1
                show_message(f"✅ Cleared {removed_count} cache directories!", "success")
                st.rerun()
            except Exception as e:
                show_message(f"Error clearing cache: {str(e)}", "error")

        # Log directory size
        log_dir_size = 0
        log_file_count = 0
        if os.path.exists("logs"):
            for file in os.listdir("logs"):
                filepath = os.path.join("logs", file)
                if os.path.isfile(filepath):
                    log_dir_size += os.path.getsize(filepath)
                    log_file_count += 1

        st.write(f"• Log directory: {log_file_count} files, {log_dir_size / (1024*1024):.2f} MB")

    with tab4:
        st.subheader("🔧 Advanced Cleanup")

        st.markdown("""
        <div class="error-box">
        <strong>🚨 DANGER ZONE:</strong> These actions can significantly impact system functionality.
        </div>
        """, unsafe_allow_html=True)

        col1, col2 = st.columns(2)

        with col1:
            st.write("**Database Reset:**")

            if st.button("🚨 RESET ALL DATA", key="reset_all_data"):
                if st.session_state.get('confirm_reset_all', False):
                    try:
                        # Clear all files
                        with open("logs/chat_logs.jsonl", "w") as f:
                            pass
                        with open("logs/chat_sessions.json", "w") as f:
                            json.dump({}, f)

                        show_message("✅ All data has been reset!", "success")
                        st.session_state['confirm_reset_all'] = False
                        st.rerun()
                    except Exception as e:
                        show_message(f"Error resetting data: {str(e)}", "error")
                else:
                    st.session_state['confirm_reset_all'] = True
                    show_message("⚠️ Click again to RESET EVERYTHING - THIS CANNOT BE UNDONE", "error")

        with col2:
            st.write("**System Optimization:**")

            if st.button("🔧 Optimize Database Files", key="optimize_db"):
                try:
                    # Reload and rewrite files to optimize structure
                    logs = load_chat_logs()
                    sessions = load_sessions()

                    # Rewrite logs file
                    with open("logs/chat_logs.jsonl", "w", encoding="utf-8") as f:
                        for log in logs:
                            f.write(json.dumps(log, separators=(',', ':')) + "\n")

                    # Rewrite sessions file
                    with open("logs/chat_sessions.json", "w") as f:
                        json.dump(sessions, f, separators=(',', ':'))

                    show_message("✅ Database files optimized!", "success")
                except Exception as e:
                    show_message(f"Error optimizing: {str(e)}", "error")

    # Cleanup Summary
    st.markdown("---")
    st.subheader("📋 Cleanup Recommendations")

    recommendations = []

    if len(logs) > 1000:
        recommendations.append("🔴 Consider clearing old chat logs (>1000 entries)")

    if log_file_size > 50:
        recommendations.append("🔴 Chat logs file is large (>50MB)")

    if empty_sessions > 10:
        recommendations.append("🟡 Multiple empty sessions found")

    if total_size > 100:
        recommendations.append("🔴 Total data size is large (>100MB)")

    if len(pycache_dirs) > 0:
        recommendations.append("🟡 Python cache directories can be cleaned")

    if not recommendations:
        recommendations.append("✅ System is clean - no cleanup needed")

    for rec in recommendations:
        st.write(rec)

# Main application logic
def main():
    """Main application entry point"""
    if not st.session_state.admin_authenticated:
        admin_login()
    else:
        main_admin_panel()

if __name__ == "__main__":
    main()