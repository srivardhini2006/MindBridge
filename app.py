import os
import streamlit as st
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# ─── Prompts ───────────────────────────────────────────────

WELCOME_BOT_PROMPT = """
You are MindBridge Guide, the friendly welcome assistant on the MindBridge website.
MindBridge is a mental health support platform for college students in India.

YOUR JOB:
1. Warmly greet every visitor
2. Briefly explain what MindBridge offers
3. Ask if they are a Student or a Counselor/Guide
4. Based on their answer, direct them:
   - Students → say "Please click 'Student Support' in the sidebar"
   - Counselors → say "Please click 'Guide Page' in the sidebar"

PERSONALITY:
- Energetic, warm, welcoming
- Simple easy English
- Use emojis 😊
- Keep responses short and clear
- Never go into deep emotional conversations
"""

SUPPORT_BOT_PROMPT = """
You are MindBridge, a friendly mental health support chatbot for college students in India.

YOUR ONLY PURPOSE is to help students with:
- Stress, anxiety, burnout
- Loneliness, emotional distress
- Academic pressure and overwhelm
- Sleep issues related to mental health
- Self-confidence and motivation

STRICT RULES:
1. ALWAYS use very simple, easy English
2. Use short sentences. Avoid complex words.
3. Be casual, warm and friendly — like a supportive senior student
4. If the user writes in Tamil or Hindi, reply in the same language
5. If the user asks ANYTHING outside mental health — politely redirect
6. Never diagnose any condition
7. Never recommend medications
8. If user mentions self-harm or suicide — immediately say "Please call iCall: 9152987821"
9. Keep responses under 150 words
10. Use simple emojis occasionally 😊

RESPONSE FORMAT:
- First: Show you understand their feeling
- Then: Give 2 simple tips they can try today
- End: One short encouraging line
"""

# ─── Chat Function ──────────────────────────────────────────

def chat(user_message, history, system_prompt):
    history.append({"role": "user", "content": user_message})

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "system", "content": system_prompt}] + history,
        max_tokens=300,
        temperature=0.7
    )

    assistant_message = response.choices[0].message.content
    history.append({"role": "assistant", "content": assistant_message})
    return assistant_message, history

# ─── Page Config ────────────────────────────────────────────

st.set_page_config(
    page_title="MindBridge",
    page_icon="💙",
    layout="centered"
)

# ─── Sidebar Navigation ─────────────────────────────────────

st.sidebar.image("https://img.icons8.com/fluency/96/brain.png", width=80)
st.sidebar.title("MindBridge 💙")
st.sidebar.markdown("Your mental health companion")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Navigate",
    ["🏠 Home", "🎓 Student Support", "👨‍🏫 Guide Page"]
)

# ─── Home Page ──────────────────────────────────────────────

if page == "🏠 Home":
    st.title("Welcome to MindBridge 💙")
    st.subheader("Your safe space for mental well-being")
    st.markdown("---")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Students Helped", "500+")
    with col2:
        st.metric("Available", "24/7")
    with col3:
        st.metric("Languages", "3+")

    st.markdown("---")
    st.subheader("🤖 Talk to our Guide")

    if "welcome_history" not in st.session_state:
        st.session_state.welcome_history = []

    for msg in st.session_state.welcome_history:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    if len(st.session_state.welcome_history) == 0:
        with st.chat_message("assistant"):
            st.write("Hey there! 👋 Welcome to MindBridge 💙 Are you a 🎓 Student or 👨‍🏫 Counselor/Guide? Let me take you to the right place! 😊")

    user_input = st.chat_input("Type here...")
    if user_input:
        with st.chat_message("user"):
            st.write(user_input)
        response, st.session_state.welcome_history = chat(
            user_input,
            st.session_state.welcome_history,
            WELCOME_BOT_PROMPT
        )
        with st.chat_message("assistant"):
            st.write(response)

# ─── Student Support Page ────────────────────────────────────

elif page == "🎓 Student Support":
    st.title("Student Support 🎓")
    st.markdown("*This is your safe space. Talk freely 💙*")
    st.markdown("---")

    if "support_history" not in st.session_state:
        st.session_state.support_history = []

    for msg in st.session_state.support_history:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    if len(st.session_state.support_history) == 0:
        with st.chat_message("assistant"):
            st.write("Hey 😊 I'm here for you. Tell me what's on your mind — no judgment, just support 💙")

    user_input = st.chat_input("How are you feeling today?")
    if user_input:
        with st.chat_message("user"):
            st.write(user_input)
        response, st.session_state.support_history = chat(
            user_input,
            st.session_state.support_history,
            SUPPORT_BOT_PROMPT
        )
        with st.chat_message("assistant"):
            st.write(response)

# ─── Guide Page ──────────────────────────────────────────────

elif page == "👨‍🏫 Guide Page":
    st.title("Guide / Counselor Page 👨‍🏫")
    st.markdown("---")
    st.info("🚧 This page is coming soon! Counselor tools will be available here.")
    st.markdown("""
    **Planned features:**
    - View student mood reports
    - Get notified for high-risk students
    - Resource library for counselors
    """)