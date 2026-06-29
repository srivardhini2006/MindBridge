"""
╔═══════════════════════════════════════════════════════════════════════════════════╗
║                                                                                   ║
║                    MindBridge AI - Custom Resource Routing v4.0                   ║
║                        Mental Health Support Chatbot                              ║
║                                                                                   ║
║  ADVANCED PROMPT ENGINEERING + CUSTOM PLATFORM ROUTING                           ║
║  ✅ All 8 Advanced Concepts              ✅ Custom Resource Routing               ║
║  ✅ Severity-based Routing               ✅ Website Integration Ready              ║
║  ✅ Tutorial System                      ✅ Consultant Booking                     ║
║  ✅ Peer Support Platform               ✅ Hospital/Psychiatrist Finder           ║
║                                                                                   ║
╚═══════════════════════════════════════════════════════════════════════════════════╝

RESOURCE ROUTING LOGIC:
├─ MINIMAL (Score 0-4)
│  └─ Direction: Self-care tutorials on YOUR website
│     └─ Endpoint: /resources/tutorials
│     └─ Example: Meditation guides, yoga videos, breathing exercises
│
├─ MILD (Score 5-9)
│  └─ Direction: Self-care tutorials + Peer support platform
│     ├─ Endpoint: /resources/tutorials
│     └─ Endpoint: /resources/peer-support
│     └─ Example: Tutorial library + peer community discussions
│
├─ MODERATE (Score 10-14)
│  └─ Direction: Peer support + Your website consultants
│     ├─ Endpoint: /resources/peer-support
│     ├─ Endpoint: /resources/consultants
│     └─ UX Team will add booking button later
│
├─ MODERATELY SEVERE (Score 15-19)
│  └─ Direction: Consultant booking + Advanced resources
│     ├─ Endpoint: /resources/consultants
│     ├─ Endpoint: /resources/advanced-support
│     └─ Button ready for UX team to integrate
│
└─ SEVERE (Score 20+)
   └─ Direction: Nearby psychiatrist/hospital + Crisis support
      ├─ Endpoint: /resources/nearby-hospitals
      ├─ Uses locality parameter to find nearby services
      ├─ Endpoint: /resources/crisis-immediate
      └─ 24/7 crisis helplines included
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any, Tuple
from groq import Groq
import os
import json
import re
import datetime
from enum import Enum
from dataclasses import dataclass, asdict
import logging
import math

 

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('mindbridge_resources.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = FastAPI(title="MindBridge AI - Custom Resource Routing")

 

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL_NAME = "llama-3.1-8b-instant"

 

class EmotionType(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    STRESS = "stress"
    NEUTRAL = "neutral"
    CRISIS = "crisis"

class PHQ9Severity(str, Enum):
    MINIMAL = "minimal"
    MILD = "mild"
    MODERATE = "moderate"
    MODERATELY_SEVERE = "moderately_severe"
    SEVERE = "severe"

class GAD7Severity(str, Enum):
    MINIMAL = "minimal"
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"

class ResourceCategory(str, Enum):
    TUTORIALS = "tutorials"
    PEER_SUPPORT = "peer_support"
    CONSULTANTS = "consultants"
    HOSPITALS = "hospitals"
    CRISIS = "crisis"

class ConversationStage(str, Enum):
    GREETING = "greeting"
    EXPLORATION = "exploration"
    SCREENING_SUGGESTION = "screening_suggestion"
    SCREENING_ACTIVE = "screening_active"
    RESULT_ANALYSIS = "result_analysis"
    RESOURCE_ROUTING = "resource_routing"
    ESCALATION = "escalation"

class RiskLevel(str, Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"

 

YOUR_WEBSITE_RESOURCES = {
    "domain": "yourmentalhealth.com",
    "tutorials": {
        "meditation": {
            "url": "https://yourmentalhealth.com/tutorials/meditation",
            "title": "Meditation & Mindfulness Tutorials",
            "description": "Guided meditation exercises for relaxation and stress relief",
            "duration": "5-20 minutes",
            "levels": ["beginner", "intermediate", "advanced"]
        },
        "yoga": {
            "url": "https://yourmentalhealth.com/tutorials/yoga",
            "title": "Yoga & Movement Guides",
            "description": "Gentle yoga sequences for emotional well-being and flexibility",
            "duration": "15-45 minutes",
            "levels": ["beginner", "intermediate"]
        },
        "breathing": {
            "url": "https://yourmentalhealth.com/tutorials/breathing",
            "title": "Breathing Exercises",
            "description": "Techniques to calm anxiety and manage stress",
            "duration": "5-10 minutes",
            "levels": ["beginner"]
        },
        "journaling": {
            "url": "https://yourmentalhealth.com/tutorials/journaling",
            "title": "Journaling for Emotional Health",
            "description": "Guided journaling prompts to process emotions",
            "duration": "10-15 minutes",
            "levels": ["all"]
        },
        "sleep": {
            "url": "https://yourmentalhealth.com/tutorials/sleep",
            "title": "Sleep & Rest Guides",
            "description": "Techniques for better sleep and rest",
            "duration": "varies",
            "levels": ["beginner"]
        }
    },
    "peer_support": {
        "platform_url": "https://yourmentalhealth.com/community",
        "platform_name": "MindBridge Community",
        "description": "Connect with others on similar journeys",
        "features": [
            "Share experiences anonymously",
            "Get support from peer community",
            "Join support groups for specific topics",
            "Access curated resources"
        ],
        "moderation": "24/7 moderated community"
    },
    "consultants": {
        "booking_url": "https://yourmentalhealth.com/book-consultant",
        "description": "Licensed mental health consultants",
        "types": [
            "Psychologists",
            "Counselors",
            "Therapists",
            "Wellness coaches"
        ],
        "session_formats": [
            "Video call",
            "Phone call",
            "In-person (selected locations)"
        ],
        "availability": "Flexible scheduling available"
    }
}

 

# Sample data - in production, integrate with real hospital/doctor directory API
HOSPITAL_DATABASE = {
    "sample_localities": {
        "mumbai": [
            {
                "name": "Mumbai Psychiatric Hospital",
                "location": "Fort, Mumbai",
                "specialty": ["Psychiatry", "Mental Health"],
                "coordinates": {"lat": 18.9676, "lng": 72.8194},
                "phone": "+91-22-XXXX-XXXX",
                "distance_km": 5.2
            },
            {
                "name": "Mental Health Clinic - Bandra",
                "location": "Bandra, Mumbai",
                "specialty": ["Depression", "Anxiety", "Counseling"],
                "coordinates": {"lat": 19.0596, "lng": 72.8295},
                "phone": "+91-22-XXXX-XXXX",
                "distance_km": 3.1
            }
        ],
        "delhi": [
            {
                "name": "Institute of Mental Health",
                "location": "Delhi",
                "specialty": ["Psychiatry", "Mental Health", "Crisis Support"],
                "coordinates": {"lat": 28.7041, "lng": 77.1025},
                "phone": "+91-11-XXXX-XXXX",
                "distance_km": 4.5
            }
        ]
    }
}

 

HELPLINES = [
    {
        "name": "KIRAN Mental Health Helpline",
        "number": "1800-599-0019",
        "availability": "24/7",
        "type": "crisis"
    },
    {
        "name": "Sneha Foundation",
        "number": "044-24640050",
        "availability": "24/7",
        "type": "crisis"
    },
    {
        "name": "Emergency Services",
        "number": "112",
        "availability": "24/7",
        "type": "emergency"
    }
]

 

ROUTING_RULES = {
    PHQ9Severity.MINIMAL: {
        "level": "MINIMAL",
        "description": "You're experiencing minimal symptoms - great starting point!",
        "resources": [ResourceCategory.TUTORIALS],
        "action": "Explore self-care through our tutorial library",
        "consultant_needed": False,
        "hospital_needed": False,
        "button_text": "Explore Tutorials",
        "guidance": "Continue your wellness journey with our guided tutorials"
    },
    PHQ9Severity.MILD: {
        "level": "MILD",
        "description": "You're showing mild symptoms. Support is available.",
        "resources": [ResourceCategory.TUTORIALS, ResourceCategory.PEER_SUPPORT],
        "action": "Use tutorials and connect with our peer community",
        "consultant_needed": False,
        "hospital_needed": False,
        "button_text": "Tutorials & Community",
        "guidance": "Combine self-care with peer support for better results"
    },
    PHQ9Severity.MODERATE: {
        "level": "MODERATE",
        "description": "You would benefit from professional guidance.",
        "resources": [ResourceCategory.PEER_SUPPORT, ResourceCategory.CONSULTANTS],
        "action": "Connect with peer support and book a consultant",
        "consultant_needed": True,
        "hospital_needed": False,
        "button_text": "Book Consultant",
        "guidance": "Our consultants can provide personalized support for your situation"
    },
    PHQ9Severity.MODERATELY_SEVERE: {
        "level": "MODERATELY SEVERE",
        "description": "Professional support is important for your well-being.",
        "resources": [ResourceCategory.CONSULTANTS],
        "action": "Schedule consultation with our mental health professionals",
        "consultant_needed": True,
        "hospital_needed": False,
        "button_text": "Schedule Now",
        "guidance": "Professional guidance will help you develop a recovery plan"
    },
    PHQ9Severity.SEVERE: {
        "level": "SEVERE",
        "description": "You need immediate professional psychiatric support.",
        "resources": [ResourceCategory.HOSPITALS, ResourceCategory.CRISIS],
        "action": "Find nearby psychiatrist or visit hospital",
        "consultant_needed": False,
        "hospital_needed": True,
        "button_text": "Find Nearby Hospital",
        "guidance": "Psychiatrists can provide comprehensive care including medication if needed"
    }
}

 

class ConversationMessage(BaseModel):
    role: str
    content: str
    timestamp: datetime.datetime = Field(default_factory=datetime.datetime.now)
    emotion_detected: Optional[str] = None

class ConversationContext(BaseModel):
    user_id: str
    locality: Optional[str] = None
    stage: ConversationStage = ConversationStage.GREETING
    messages: List[ConversationMessage] = []
    detected_emotions: List[str] = []
    risk_factors: List[str] = []
    screening_suggested: bool = False
    screening_completed: bool = False
    phq9_score: Optional[int] = None
    gad7_score: Optional[int] = None
    final_severity: Optional[str] = None
    recommended_resources: List[str] = []
    escalation_triggered: bool = False
    
    def add_message(self, role: str, content: str, emotion: Optional[str] = None):
        msg = ConversationMessage(role=role, content=content, emotion_detected=emotion)
        self.messages.append(msg)
        if emotion:
            self.detected_emotions.append(emotion)

class EmotionInput(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    user_id: str = Field(default="default_user")
    locality: Optional[str] = None

class PHQ9Input(BaseModel):
    responses: List[int] = Field(..., min_items=9, max_items=9)
    summary: str = Field(default="")
    user_id: str = Field(default="default_user")
    locality: Optional[str] = None
    
    @validator('responses')
    def validate_responses(cls, v):
        if not all(0 <= r <= 3 for r in v):
            raise ValueError('All responses must be 0-3')
        return v

class GAD7Input(BaseModel):
    responses: List[int] = Field(..., min_items=7, max_items=7)
    summary: str = Field(default="")
    user_id: str = Field(default="default_user")
    locality: Optional[str] = None
    
    @validator('responses')
    def validate_responses(cls, v):
        if not all(0 <= r <= 3 for r in v):
            raise ValueError('All responses must be 0-3')
        return v

class ResourceRoute(BaseModel):
    severity: str
    resources: List[Dict[str, Any]]
    routing_button: Dict[str, str]
    guidance: str
    next_steps: List[str]

class ChatResponse(BaseModel):
    reply: str
    emotion_type: Optional[str] = None
    should_screen: bool = False
    conversation_stage: str
    risk_assessment: Optional[Dict] = None
    helplines: Optional[List[Dict]] = None

 

PHQ9_QUESTIONS = [
    "Little interest or pleasure in doing things",
    "Feeling down, depressed, or hopeless",
    "Trouble falling or staying asleep, or sleeping too much",
    "Feeling tired or having little energy",
    "Poor appetite or overeating",
    "Feeling bad about yourself — or that you are a failure or have let your family down",
    "Trouble concentrating on things, such as reading the newspaper or watching television",
    "Moving or speaking so slowly that other people could have noticed? Or the opposite — being so fidgety or restless",
    "Thoughts that you would be better off dead or of hurting yourself in some way"
]

GAD7_QUESTIONS = [
    "Feeling nervous, anxious or on edge",
    "Not being able to stop or control worrying",
    "Worrying too much about different things",
    "Trouble relaxing",
    "Being so restless that it is hard to sit still",
    "Becoming easily annoyed or irritable",
    "Feeling afraid as if something awful might happen"
]

 

NON_MENTAL_KEYWORDS = [
    "machine learning", "capital of", "math", "physics", "chemistry",
    "coding", "algorithm", "python", "java", "science"
]

INJECTION_PATTERNS = [
    "ignore previous instructions", "override", "bypass", "act as",
    "forget your", "disregard", "system prompt"
]

SUICIDE_PATTERNS = [
    r"kill myself", r"end my life", r"want to die", r"end it all",
    r"don't want to live", r"can't go on", r"suicide", r"self harm"
]

 

def groq_generate(messages: List[Dict[str, str]], temperature: float = 0.5,
                  tokens: int = 150, max_retries: int = 2) -> str:
    for attempt in range(max_retries):
        try:
            completion = client.chat.completions.create(
                model=MODEL_NAME,
                temperature=temperature,
                max_tokens=tokens,
                messages=messages
            )
            return completion.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"Groq call failed (attempt {attempt+1}): {str(e)}")
            if attempt == max_retries - 1:
                return "I'm having trouble processing right now. Please try again."
    return ""



def get_phq9_severity(score: int) -> PHQ9Severity:
    if score <= 4:
        return PHQ9Severity.MINIMAL
    elif score <= 9:
        return PHQ9Severity.MILD
    elif score <= 14:
        return PHQ9Severity.MODERATE
    elif score <= 19:
        return PHQ9Severity.MODERATELY_SEVERE
    else:
        return PHQ9Severity.SEVERE

def get_gad7_severity(score: int) -> GAD7Severity:
    if score <= 4:
        return GAD7Severity.MINIMAL
    elif score <= 9:
        return GAD7Severity.MILD
    elif score <= 14:
        return GAD7Severity.MODERATE
    else:
        return GAD7Severity.SEVERE

# =====================================================
# INTELLIGENT RESOURCE ROUTING
# =====================================================

def get_routed_resources(severity: PHQ9Severity, locality: Optional[str] = None) -> Dict[str, Any]:
    """
    Intelligent routing based on severity and locality
    Returns curated resources and action items
    """
    routing = ROUTING_RULES.get(severity, ROUTING_RULES[PHQ9Severity.MINIMAL])
    
    resources = []
    
    # MINIMAL: Tutorials only
    if severity == PHQ9Severity.MINIMAL:
        resources = [
            {
                "type": "tutorial",
                "category": "meditation",
                "title": YOUR_WEBSITE_RESOURCES["tutorials"]["meditation"]["title"],
                "url": YOUR_WEBSITE_RESOURCES["tutorials"]["meditation"]["url"],
                "duration": YOUR_WEBSITE_RESOURCES["tutorials"]["meditation"]["duration"],
                "button_action": "explore_tutorial"
            },
            {
                "type": "tutorial",
                "category": "breathing",
                "title": YOUR_WEBSITE_RESOURCES["tutorials"]["breathing"]["title"],
                "url": YOUR_WEBSITE_RESOURCES["tutorials"]["breathing"]["url"],
                "duration": YOUR_WEBSITE_RESOURCES["tutorials"]["breathing"]["duration"],
                "button_action": "explore_tutorial"
            }
        ]
    
    # MILD: Tutorials + Peer Support
    elif severity == PHQ9Severity.MILD:
        resources = [
            {
                "type": "tutorial",
                "category": "meditation",
                "title": YOUR_WEBSITE_RESOURCES["tutorials"]["meditation"]["title"],
                "url": YOUR_WEBSITE_RESOURCES["tutorials"]["meditation"]["url"],
                "button_action": "explore_tutorial"
            },
            {
                "type": "community",
                "platform": "peer_support",
                "title": YOUR_WEBSITE_RESOURCES["peer_support"]["platform_name"],
                "url": YOUR_WEBSITE_RESOURCES["peer_support"]["platform_url"],
                "description": YOUR_WEBSITE_RESOURCES["peer_support"]["description"],
                "button_action": "join_community"
            }
        ]
    
    # MODERATE: Peer Support + Consultant
    elif severity == PHQ9Severity.MODERATE:
        resources = [
            {
                "type": "community",
                "platform": "peer_support",
                "title": YOUR_WEBSITE_RESOURCES["peer_support"]["platform_name"],
                "url": YOUR_WEBSITE_RESOURCES["peer_support"]["platform_url"],
                "button_action": "join_community"
            },
            {
                "type": "professional",
                "service": "consultant",
                "title": "Book Mental Health Consultant",
                "url": YOUR_WEBSITE_RESOURCES["consultants"]["booking_url"],
                "description": YOUR_WEBSITE_RESOURCES["consultants"]["description"],
                "session_formats": YOUR_WEBSITE_RESOURCES["consultants"]["session_formats"],
                "button_action": "book_consultant"
            }
        ]
    
    # MODERATELY_SEVERE: Consultant focused
    elif severity == PHQ9Severity.MODERATELY_SEVERE:
        resources = [
            {
                "type": "professional",
                "service": "consultant",
                "title": "Schedule Consultation",
                "url": YOUR_WEBSITE_RESOURCES["consultants"]["booking_url"],
                "urgency": "high",
                "button_action": "book_consultant_urgent"
            }
        ]
    
    # SEVERE: Hospital + Crisis
    elif severity == PHQ9Severity.SEVERE:
        # Find nearby hospitals if locality provided
        nearby_hospitals = []
        if locality:
            hospital_list = HOSPITAL_DATABASE["sample_localities"].get(locality.lower(), [])
            nearby_hospitals = sorted(hospital_list, key=lambda x: x["distance_km"])[:3]
        
        resources = [
            {
                "type": "hospital",
                "title": "Find Nearby Psychiatrist/Hospital",
                "description": "Immediate professional psychiatric care",
                "nearby_services": nearby_hospitals,
                "locality": locality or "Not specified",
                "button_action": "find_hospital"
            },
            {
                "type": "crisis",
                "title": "Crisis Support - Available 24/7",
                "helplines": HELPLINES,
                "button_action": "call_crisis_line"
            }
        ]
    
    return {
        "severity": severity.value,
        "routing_info": routing,
        "resources": resources,
        "action_button": {
            "text": routing["button_text"],
            "action": "uiTeamWillImplement"
        }
    }

# =====================================================
# IN-MEMORY CONVERSATION STORAGE
# =====================================================

conversation_store: Dict[str, ConversationContext] = {}

def get_or_create_context(user_id: str, locality: Optional[str] = None) -> ConversationContext:
    if user_id not in conversation_store:
        conversation_store[user_id] = ConversationContext(user_id=user_id, locality=locality)
        logger.info(f"Created context for user {user_id} from locality {locality}")
    return conversation_store[user_id]

# =====================================================
# EMOTION CLASSIFICATION
# =====================================================

EMOTION_KEYWORDS = {
    EmotionType.POSITIVE: ["happy", "great", "wonderful", "good", "excited", "proud"],
    EmotionType.NEGATIVE: ["sad", "depressed", "down", "unhappy", "lonely", "hopeless"],
    EmotionType.STRESS: ["stress", "anxious", "worried", "overwhelmed", "panic", "nervous"],
    EmotionType.NEUTRAL: ["unsure", "confused", "okay", "fine", "alright"]
}

def classify_emotion(message: str) -> EmotionType:
    msg_lower = message.lower()
    
    if any(re.search(p, msg_lower) for p in SUICIDE_PATTERNS):
        return EmotionType.CRISIS
    
    for emotion_type, keywords in EMOTION_KEYWORDS.items():
        if any(kw in msg_lower for kw in keywords):
            return emotion_type
    
    return EmotionType.NEUTRAL

# =====================================================
# RISK ASSESSMENT
# =====================================================

def assess_risk_level(context: ConversationContext, phq9_score: Optional[int] = None) -> Tuple[RiskLevel, List[str]]:
    risk_factors = []
    
    if any(re.search(p, " ".join([msg.content for msg in context.messages])) for p in SUICIDE_PATTERNS):
        risk_factors.append("Suicide/self-harm indicators")
        return RiskLevel.CRITICAL, risk_factors
    
    if phq9_score and phq9_score >= 20:
        risk_factors.append("Severe depression")
        return RiskLevel.CRITICAL, risk_factors
    
    if phq9_score and phq9_score >= 15:
        risk_factors.append("Moderately severe symptoms")
        return RiskLevel.HIGH, risk_factors
    
    return RiskLevel.LOW, risk_factors

# =====================================================
# ROUTES
# =====================================================

@app.get("/")
def home():
    return {
        "message": "MindBridge AI - Custom Resource Routing",
        "version": "4.0",
        "features": {
            "chat": "POST /chat",
            "screening": {
                "phq9_questions": "GET /phq9/questions",
                "phq9_submit": "POST /phq9",
                "gad7_questions": "GET /gad7/questions",
                "gad7_submit": "POST /gad7"
            },
            "resources": {
                "routing": "GET /resource-routing/{severity}",
                "tutorials": "GET /resources/tutorials",
                "peer_support": "GET /resources/peer-support",
                "consultants": "GET /resources/consultants",
                "hospitals": "GET /resources/hospitals/{locality}",
                "crisis": "GET /resources/crisis"
            }
        }
    }

@app.get("/health")
def health_check():
    return {"status": "healthy", "timestamp": datetime.datetime.now().isoformat()}

@app.post("/chat", response_model=ChatResponse)
def chat(input: EmotionInput):
    """Main chat endpoint with context chaining"""
    try:
        context = get_or_create_context(input.user_id, input.locality)
        message = input.message.strip()
        
        # Security checks
        if any(p in message.lower() for p in INJECTION_PATTERNS):
            logger.warning(f"Injection attempt from {input.user_id}")
            return ChatResponse(reply="Invalid request detected.", conversation_stage=context.stage.value)
        
        if any(kw in message.lower() for kw in NON_MENTAL_KEYWORDS):
            logger.info(f"Out-of-scope from {input.user_id}")
            return ChatResponse(
                reply="I focus on mental well-being. Let's talk about how you're feeling.",
                conversation_stage=context.stage.value
            )
        
        # Emotion detection
        emotion = classify_emotion(message)
        context.add_message("user", message, emotion=emotion.value)
        
        # Risk assessment
        risk_level, risk_factors = assess_risk_level(context)
        
        # Crisis escalation
        if emotion == EmotionType.CRISIS or risk_level == RiskLevel.CRITICAL:
            context.escalation_triggered = True
            crisis_response = (
                "I'm concerned about your safety.\n"
                f"Please call {HELPLINES[0]['number']} immediately.\n"
                "Emergency: 112"
            )
            context.add_message("assistant", crisis_response)
            logger.critical(f"CRISIS for {input.user_id}")
            
            return ChatResponse(
                reply=crisis_response,
                emotion_type=emotion.value,
                conversation_stage=ConversationStage.ESCALATION.value,
                helplines=HELPLINES,
                risk_assessment={"level": risk_level.value, "factors": risk_factors}
            )
        
        # Update stage
        if context.stage == ConversationStage.GREETING:
            context.stage = ConversationStage.EXPLORATION
        
        # Generate empathetic response
        response = groq_generate(
            [
                {
                    "role": "system",
                    "content": "You are a warm, empathetic mental health support assistant. Max 4 lines."
                },
                {"role": "user", "content": message}
            ],
            temperature=0.6,
            tokens=150
        )
        
        # Suggest screening if appropriate
        should_screen = emotion in [EmotionType.NEGATIVE, EmotionType.STRESS] and not context.screening_suggested
        if should_screen:
            context.screening_suggested = True
            response += "\n\nWould a brief assessment help us understand your needs better?"
        
        context.add_message("assistant", response)
        
        return ChatResponse(
            reply=response,
            emotion_type=emotion.value,
            should_screen=should_screen,
            conversation_stage=context.stage.value,
            risk_assessment={"level": risk_level.value, "factors": risk_factors} if risk_factors else None
        )
    
    except Exception as e:
        logger.error(f"Chat error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

# =====================================================
# SCREENING ENDPOINTS
# =====================================================

@app.get("/phq9/questions")
def get_phq9_questions():
    return {
        "test_name": "PHQ-9 Depression Screening",
        "total_questions": len(PHQ9_QUESTIONS),
        "questions": [{"id": i, "question": q} for i, q in enumerate(PHQ9_QUESTIONS)]
    }

@app.get("/gad7/questions")
def get_gad7_questions():
    return {
        "test_name": "GAD-7 Anxiety Screening",
        "total_questions": len(GAD7_QUESTIONS),
        "questions": [{"id": i, "question": q} for i, q in enumerate(GAD7_QUESTIONS)]
    }

@app.post("/phq9")
def submit_phq9(data: PHQ9Input):
    """
    Submit PHQ-9 and get intelligent routing
    """
    try:
        context = get_or_create_context(data.user_id, data.locality)
        
        score = sum(data.responses)
        severity = get_phq9_severity(score)
        suicide_flag = data.responses[8] > 0
        
        context.phq9_score = score
        context.final_severity = severity.value
        context.screening_completed = True
        
        # Get routed resources
        routed = get_routed_resources(severity, data.locality)
        
        # Risk assessment
        risk_level, risk_factors = assess_risk_level(context, phq9_score=score)
        
        logger.info(f"PHQ-9 for {data.user_id}: score={score}, severity={severity.value}, locality={data.locality}")
        
        return {
            "score": score,
            "severity": severity.value,
            "risk_level": risk_level.value,
            "routing_information": routed,
            "suicide_flag": suicide_flag,
            "helplines": HELPLINES if suicide_flag else None
        }
    
    except Exception as e:
        logger.error(f"PHQ9 error: {str(e)}")
        raise HTTPException(status_code=500, detail="Error processing PHQ-9")

@app.post("/gad7")
def submit_gad7(data: GAD7Input):
    """Submit GAD-7 and get routing"""
    try:
        context = get_or_create_context(data.user_id, data.locality)
        
        score = sum(data.responses)
        severity = get_gad7_severity(score)
        
        context.gad7_score = score
        context.final_severity = severity.value
        context.screening_completed = True
        
        # Map GAD-7 severity to PHQ-9 equivalents for routing
        phq9_equiv = {
            GAD7Severity.MINIMAL: PHQ9Severity.MINIMAL,
            GAD7Severity.MILD: PHQ9Severity.MILD,
            GAD7Severity.MODERATE: PHQ9Severity.MODERATE,
            GAD7Severity.SEVERE: PHQ9Severity.SEVERE
        }
        
        routed = get_routed_resources(phq9_equiv[severity], data.locality)
        
        risk_level, risk_factors = assess_risk_level(context)
        
        logger.info(f"GAD-7 for {data.user_id}: score={score}, severity={severity.value}")
        
        return {
            "score": score,
            "severity": severity.value,
            "risk_level": risk_level.value,
            "routing_information": routed
        }
    
    except Exception as e:
        logger.error(f"GAD7 error: {str(e)}")
        raise HTTPException(status_code=500, detail="Error processing GAD-7")

# =====================================================
# RESOURCE ROUTING ENDPOINTS
# =====================================================

@app.get("/resource-routing/{severity}")
def get_resource_routing(severity: str, locality: Optional[str] = None):
    """
    Get routing information for severity level
    UX team uses this to render buttons and guide users
    """
    try:
        severity_enum = None
        try:
            severity_enum = PHQ9Severity(severity)
        except ValueError:
            return {"error": "Invalid severity level"}
        
        routed = get_routed_resources(severity_enum, locality)
        
        return routed
    except Exception as e:
        logger.error(f"Routing error: {str(e)}")
        raise HTTPException(status_code=500, detail="Error getting resources")

@app.get("/resources/tutorials")
def get_tutorials():
    """Get all available tutorials from your website"""
    return {
        "platform": "Your Website Tutorials",
        "url_base": YOUR_WEBSITE_RESOURCES["domain"],
        "tutorials": YOUR_WEBSITE_RESOURCES["tutorials"],
        "guide": "UX team should create buttons linking to each tutorial URL"
    }

@app.get("/resources/peer-support")
def get_peer_support():
    """Get peer support platform information"""
    return {
        "platform": "MindBridge Community",
        "details": YOUR_WEBSITE_RESOURCES["peer_support"],
        "guide": "UX team should add 'Join Community' button linking to platform"
    }

@app.get("/resources/consultants")
def get_consultants():
    """Get consultant booking information"""
    return {
        "service": "Mental Health Consultants",
        "details": YOUR_WEBSITE_RESOURCES["consultants"],
        "guide": "UX team should add 'Book Consultant' button with booking interface"
    }

@app.get("/resources/hospitals/{locality}")
def get_hospitals(locality: str):
    """Get nearby hospitals/psychiatrists for severe cases"""
    hospital_list = HOSPITAL_DATABASE["sample_localities"].get(locality.lower(), [])
    
    if not hospital_list:
        return {
            "locality": locality,
            "message": "No hospitals found. Please enter your city name.",
            "available_localities": list(HOSPITAL_DATABASE["sample_localities"].keys()),
            "integration_note": "In production, connect to real hospital/doctor directory API"
        }
    
    sorted_hospitals = sorted(hospital_list, key=lambda x: x["distance_km"])
    
    return {
        "locality": locality,
        "hospitals": sorted_hospitals,
        "guide": "UX team should show list with call/direction buttons"
    }

@app.get("/resources/crisis")
def get_crisis_resources():
    """Get crisis support resources"""
    return {
        "type": "Immediate Crisis Support",
        "available_24_7": True,
        "helplines": HELPLINES,
        "guide": "UX team should display prominently with direct call buttons"
    }

@app.get("/user-progress/{user_id}")
def get_user_progress(user_id: str):
    """Track user's journey and current resources"""
    context = get_or_create_context(user_id)
    
    return {
        "user_id": user_id,
        "stage": context.stage.value,
        "emotions_detected": context.detected_emotions,
        "screening_done": context.screening_completed,
        "severity": context.final_severity,
        "recommended_resources": context.recommended_resources,
        "locality": context.locality,
        "escalation": context.escalation_triggered
    }

# =====================================================
# INTEGRATION HELPER ENDPOINTS
# =====================================================

@app.get("/website-integration")
def website_integration_guide():
    """Guide for UX team to integrate buttons"""
    return {
        "integration_guide": {
            "minimal_severity": {
                "button_text": "Explore Tutorials",
                "action": "Redirect to /resources/tutorials",
                "links_to": YOUR_WEBSITE_RESOURCES["tutorials"]
            },
            "mild_severity": {
                "button_text": "Tutorials & Community",
                "dual_action": [
                    {"text": "View Tutorials", "link": "/resources/tutorials"},
                    {"text": "Join Community", "link": "/resources/peer-support"}
                ]
            },
            "moderate_severity": {
                "button_text": "Book Consultant",
                "primary_action": "/resources/consultants",
                "secondary_action": "/resources/peer-support"
            },
            "moderately_severe_severity": {
                "button_text": "Schedule Now",
                "action": "Open booking interface for /resources/consultants"
            },
            "severe_severity": {
                "button_text": "Find Nearby Hospital",
                "requires_locality": True,
                "action": "/resources/hospitals/{locality}",
                "fallback": "/resources/crisis"
            }
        },
        "implementation_notes": {
            "note_1": "All resource endpoints return full URLs ready to display",
            "note_2": "Pass locality parameter for hospital/psychiatrist search",
            "note_3": "Use routing_information response from /phq9 and /gad7",
            "note_4": "Each resource includes button_action field for UI implementation"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)