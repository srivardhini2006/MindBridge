import os
import uuid
import random
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from groq import Groq
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure

load_dotenv()

# ── Gmail Config ──────────────────────────────────────────────
GMAIL_USER = os.getenv("GMAIL_USER")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")

# ── OTP Storage (in-memory) ───────────────────────────────────
otp_store = {}  # { email: otp }

# ── Groq Client ───────────────────────────────────────────────
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# ── MongoDB Client ────────────────────────────────────────────
MONGO_URI = os.getenv("MONGO_URI")
try:
    mongo_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    mongo_client.admin.command("ping")
    print("✅ MongoDB connected successfully!")
    db = mongo_client["mindbridge_db"]
    students_col     = db["students"]
    screenings_col   = db["screenings"]
    voice_reports_col = db["voice_reports"]
    chat_logs_col    = db["chat_logs"]
except ConnectionFailure:
    print("❌ MongoDB connection failed. Check your MONGO_URI in .env")
    db = None

# ── FastAPI App ───────────────────────────────────────────────
app = FastAPI(title="MindBridge API", version="2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Prompts ───────────────────────────────────────────────────
WELCOME_BOT_PROMPT = """
You are MindBridge Guide, the friendly welcome assistant on the MindBridge website.
MindBridge is a mental health support platform for college students in India.

YOUR JOB:
1. Warmly greet every visitor
2. Briefly explain what MindBridge offers
3. Ask if they are a Student or a Counselor/Guide
4. Based on their answer, direct them:
   - Students → say "Please click 'I am a Student' button on this page"
   - Counselors → say "Please click 'I am a Consultant' button on this page"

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
3. Be casual, warm and friendly like a supportive senior student
4. If the user writes in Tamil or Hindi, reply in the same language
5. If the user asks ANYTHING outside mental health, politely redirect
6. Never diagnose any condition
7. Never recommend medications
8. If user mentions self-harm or suicide, immediately say "Please call iCall: 9152987821"
9. Keep responses under 150 words
10. Use simple emojis occasionally 😊

RESPONSE FORMAT:
- First: Show you understand their feeling
- Then: Give 2 simple tips they can try today
- End: One short encouraging line
"""

ANALYZE_PROMPT = """
You are a mental health AI analyst. When given a student's speech transcript,
analyze it and respond ONLY in valid JSON format with these exact fields:
{
  "english_summary": "2-3 sentence English summary",
  "detected_emotions": ["emotion1", "emotion2"],
  "severity": "Mild or Moderate or Severe",
  "flag_counselor": true or false,
  "reason": "one sentence reason for severity"
}
No extra text, no markdown, no explanation. Only JSON.
"""

# ── Conversation Histories (in-memory) ────────────────────────
welcome_histories = {}
support_histories = {}

# ── Request Models ────────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"
    student_email: str = ""
    student_name: str = ""

class ScreeningRequest(BaseModel):
    student_name: str
    student_email: str
    mood: str
    phq9_score: int
    phq9_severity: str
    gad7_score: int
    gad7_severity: str
    pss_score: int
    pss_severity: str
    sleep_score: int
    sleep_severity: str
    overall_severity: str

class VoiceReportRequest(BaseModel):
    student_name: str
    student_email: str
    language: str
    transcript: str
    english_summary: str
    emotions: list
    severity: str
    flag_counselor: bool
    reason: str

class MarkReadRequest(BaseModel):
    report_id: str

class OTPRequest(BaseModel):
    email: str
    name: str

# ── Helper ────────────────────────────────────────────────────
def get_response(message, history, system_prompt):
    history.append({"role": "user", "content": message})
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "system", "content": system_prompt}] + history,
        max_tokens=300,
        temperature=0.7
    )
    reply = response.choices[0].message.content
    history.append({"role": "assistant", "content": reply})
    return reply

def get_overall_severity(severities):
    if "Severe" in severities:
        return "Severe"
    elif "Moderate" in severities:
        return "Moderate"
    return "Mild"

def serialize(doc):
    """Convert MongoDB document to JSON-serializable dict"""
    if doc:
        doc["_id"] = str(doc["_id"])
    return doc

# ── Root ──────────────────────────────────────────────────────
@app.get("/")
def root():
    mongo_status = "connected" if db is not None else "disconnected"
    return {
        "status": "MindBridge API is running 💙",
        "mongodb": mongo_status,
        "version": "2.0"
    }

# ── Send OTP ──────────────────────────────────────────────────
@app.post("/send-otp")
def send_otp(req: OTPRequest):
    try:
        # Generate 6-digit OTP
        otp = str(random.randint(100000, 999999))
        otp_store[req.email] = otp

        # Build email
        msg = MIMEMultipart("alternative")
        msg["Subject"] = "MindBridge — Your Verification OTP"
        msg["From"] = GMAIL_USER
        msg["To"] = req.email

        html = f"""
        <div style="font-family:'DM Sans',Arial,sans-serif;max-width:480px;margin:0 auto;background:#fdf6f0;border-radius:20px;overflow:hidden">
          <div style="background:linear-gradient(135deg,#e8735a,#f4a97f);padding:32px;text-align:center">
            <div style="font-size:2rem">🧠</div>
            <h1 style="color:white;font-size:1.4rem;margin:10px 0 4px">MindBridge</h1>
            <p style="color:rgba(255,255,255,0.85);font-size:0.88rem">Student Verification</p>
          </div>
          <div style="padding:32px;background:white">
            <p style="color:#1a2b4a;font-size:1rem;margin-bottom:8px">Hi <strong>{req.name}</strong> 👋</p>
            <p style="color:#4a5568;font-size:0.92rem;line-height:1.6;margin-bottom:24px">
              Use the OTP below to verify your identity on MindBridge. This code expires in <strong>10 minutes</strong>.
            </p>
            <div style="background:#fdf6f0;border:2px dashed #e8735a;border-radius:16px;padding:24px;text-align:center;margin-bottom:24px">
              <p style="color:#4a5568;font-size:0.8rem;font-weight:600;text-transform:uppercase;letter-spacing:1px;margin-bottom:8px">Your OTP</p>
              <p style="font-size:2.8rem;font-weight:900;color:#e8735a;letter-spacing:10px;margin:0">{otp}</p>
            </div>
            <p style="color:#94a3b8;font-size:0.78rem;line-height:1.6">
              If you didn't request this, please ignore this email. Your account is safe 💙
            </p>
          </div>
          <div style="background:#f9e8e0;padding:16px;text-align:center">
            <p style="color:#e8735a;font-size:0.75rem;font-weight:600">Built with 💙 at CIT Coimbatore</p>
          </div>
        </div>
        """

        msg.attach(MIMEText(html, "html"))

        # Send via Gmail SMTP
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
            server.sendmail(GMAIL_USER, req.email, msg.as_string())

        print(f"✅ OTP sent to {req.email}")
        return {"success": True, "message": f"OTP sent to {req.email}"}

    except Exception as e:
        print(f"❌ Email error: {str(e)}")
        # Fallback — return OTP in response for demo safety
        return {"success": False, "message": str(e), "fallback_otp": otp_store.get(req.email, "")}

# ── Verify OTP ────────────────────────────────────────────────
@app.post("/verify-otp")
def verify_otp(data: dict):
    email = data.get("email", "")
    entered = data.get("otp", "")
    stored = otp_store.get(email, "")
    if entered == stored:
        otp_store.pop(email, None)  # Clear after use
        return {"success": True, "message": "OTP verified ✅"}
    return {"success": False, "message": "Incorrect OTP ❌"}

# ── Chat Endpoints ────────────────────────────────────────────
@app.post("/welcome")
def welcome_chat(req: ChatRequest):
    if req.session_id not in welcome_histories:
        welcome_histories[req.session_id] = []
    reply = get_response(
        req.message,
        welcome_histories[req.session_id],
        WELCOME_BOT_PROMPT
    )
    return {"response": reply}

@app.post("/support")
def support_chat(req: ChatRequest):
    if req.session_id not in support_histories:
        support_histories[req.session_id] = []

    reply = get_response(
        req.message,
        support_histories[req.session_id],
        SUPPORT_BOT_PROMPT
    )

    # Save chat log to MongoDB
    if db is not None and req.student_email:
        chat_logs_col.insert_one({
            "student_email": req.student_email,
            "student_name": req.student_name,
            "session_id": req.session_id,
            "message": req.message,
            "response": reply,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })

    return {"response": reply}

@app.post("/analyze")
def analyze_voice(req: ChatRequest):
    reply = get_response(req.message, [], ANALYZE_PROMPT)
    return {"response": reply}

# ── Screening Endpoints ───────────────────────────────────────
@app.post("/screening")
def submit_screening(data: ScreeningRequest):
    if db is None:
        return {"success": False, "message": "Database not connected"}

    # Upsert student profile
    students_col.update_one(
        {"email": data.student_email},
        {"$set": {
            "email": data.student_email,
            "name": data.student_name,
            "last_seen": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }},
        upsert=True
    )

    # Save screening result
    screening = {
        "id": str(uuid.uuid4())[:8],
        "student_name": data.student_name,
        "student_email": data.student_email,
        "mood": data.mood,
        "phq9": {"score": data.phq9_score, "severity": data.phq9_severity},
        "gad7": {"score": data.gad7_score, "severity": data.gad7_severity},
        "pss":  {"score": data.pss_score,  "severity": data.pss_severity},
        "sleep": {"score": data.sleep_score, "severity": data.sleep_severity},
        "overall_severity": data.overall_severity,
        "flag_counselor": data.overall_severity == "Severe",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": "unread"
    }
    screenings_col.insert_one(screening)

    return {
        "success": True,
        "message": "Screening saved successfully",
        "screening_id": screening["id"],
        "flagged": screening["flag_counselor"]
    }

@app.get("/screenings")
def get_screenings():
    if db is None:
        return {"total": 0, "unread": 0, "flagged": 0, "screenings": []}

    all_screenings = list(screenings_col.find().sort("timestamp", -1))
    for s in all_screenings:
        s["_id"] = str(s["_id"])

    return {
        "total": len(all_screenings),
        "unread": len([s for s in all_screenings if s.get("status") == "unread"]),
        "flagged": len([s for s in all_screenings if s.get("flag_counselor")]),
        "screenings": all_screenings
    }

@app.put("/screening/read/{screening_id}")
def mark_screening_read(screening_id: str):
    if db is None:
        return {"success": False}
    screenings_col.update_one(
        {"id": screening_id},
        {"$set": {"status": "read"}}
    )
    return {"success": True, "message": "Screening marked as read"}

# ── Voice Report Endpoints ────────────────────────────────────
@app.post("/voice-report")
def submit_voice_report(report: VoiceReportRequest):
    if db is None:
        return {"success": False, "message": "Database not connected"}

    new_report = {
        "id": str(uuid.uuid4())[:8],
        "student_name": report.student_name,
        "student_email": report.student_email,
        "language": report.language,
        "transcript": report.transcript,
        "english_summary": report.english_summary,
        "emotions": report.emotions,
        "severity": report.severity,
        "flag_counselor": report.flag_counselor,
        "reason": report.reason,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": "unread"
    }
    voice_reports_col.insert_one(new_report)

    return {
        "success": True,
        "message": "Voice report submitted successfully",
        "report_id": new_report["id"],
        "flagged": report.flag_counselor
    }

@app.get("/voice-reports")
def get_voice_reports():
    if db is None:
        return {"total": 0, "unread": 0, "flagged": 0, "reports": []}

    all_reports = list(voice_reports_col.find().sort("timestamp", -1))
    for r in all_reports:
        r["_id"] = str(r["_id"])

    return {
        "total": len(all_reports),
        "unread": len([r for r in all_reports if r.get("status") == "unread"]),
        "flagged": len([r for r in all_reports if r.get("flag_counselor")]),
        "reports": all_reports
    }

@app.put("/voice-report/read/{report_id}")
def mark_voice_report_read(report_id: str):
    if db is None:
        return {"success": False}
    voice_reports_col.update_one(
        {"id": report_id},
        {"$set": {"status": "read"}}
    )
    return {"success": True, "message": "Report marked as read"}

# ── Chat Logs Endpoint ────────────────────────────────────────
@app.get("/chat-logs")
def get_chat_logs():
    if db is None:
        return {"total": 0, "logs": []}

    logs = list(chat_logs_col.find().sort("timestamp", -1).limit(100))
    for l in logs:
        l["_id"] = str(l["_id"])

    return {"total": len(logs), "logs": logs}

# ── Consultant ↔ Student Messaging ───────────────────────────
class DirectMessage(BaseModel):
    from_role: str        # "consultant" or "student"
    from_name: str
    to_email: str         # student email (used as conversation key)
    message: str

@app.post("/direct-message")
def send_direct_message(msg: DirectMessage):
    if db is None:
        return {"success": False, "message": "Database not connected"}
    new_msg = {
        "id": str(uuid.uuid4())[:8],
        "from_role": msg.from_role,
        "from_name": msg.from_name,
        "to_email": msg.to_email,
        "message": msg.message,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "read": False
    }
    db["direct_messages"].insert_one(new_msg)
    return {"success": True, "message": "Message sent!"}

@app.get("/direct-messages/{student_email}")
def get_direct_messages(student_email: str):
    if db is None:
        return {"messages": []}
    msgs = list(db["direct_messages"].find(
        {"to_email": student_email}
    ).sort("timestamp", 1))
    for m in msgs:
        m["_id"] = str(m["_id"])
    # Mark all as read
    db["direct_messages"].update_many(
        {"to_email": student_email, "from_role": "consultant"},
        {"$set": {"read": True}}
    )
    return {"messages": msgs}

@app.get("/consultant-messages/{student_email}")
def get_consultant_view_messages(student_email: str):
    if db is None:
        return {"messages": []}
    msgs = list(db["direct_messages"].find(
        {"to_email": student_email}
    ).sort("timestamp", 1))
    for m in msgs:
        m["_id"] = str(m["_id"])
    return {"messages": msgs}

@app.get("/unread-messages/{student_email}")
def get_unread_count(student_email: str):
    if db is None:
        return {"count": 0}
    count = db["direct_messages"].count_documents({
        "to_email": student_email,
        "from_role": "consultant",
        "read": False
    })
    return {"count": count}

# ── Dashboard Stats ───────────────────────────────────────────
@app.get("/dashboard-stats")
def get_dashboard_stats():
    if db is None:
        return {}

    total_students = students_col.count_documents({})
    total_screenings = screenings_col.count_documents({})
    severe_cases = screenings_col.count_documents({"overall_severity": "Severe"})
    unread_reports = voice_reports_col.count_documents({"status": "unread"})
    today = datetime.now().strftime("%Y-%m-%d")
    screened_today = screenings_col.count_documents({"timestamp": {"$regex": f"^{today}"}})

    return {
        "total_students": total_students,
        "total_screenings": total_screenings,
        "severe_cases": severe_cases,
        "unread_voice_reports": unread_reports,
        "screened_today": screened_today
    }
