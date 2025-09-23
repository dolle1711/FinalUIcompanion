from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any, Union
import uuid
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt
import json

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET', 'your-secret-key-here')
JWT_ALGORITHM = 'HS256'

# Create the main app
app = FastAPI(title="CompanionMatch MVP", version="1.0.0")
api_router = APIRouter(prefix="/api")

# Security
security = HTTPBearer()

# --- COMPLETE MODELS ---

class UserRole(str):
    COMPANION = "companion"
    CUSTOMER = "customer"

class UserBase(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    full_name: str
    role: str  # companion or customer
    verified: bool = False
    onboarded: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(UserBase):
    pass

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: User

# Onboarding Models
class OnboardingQuestion(BaseModel):
    id: str
    question_text: str
    question_type: str  # slider, multiple_choice, tags
    options: Optional[List[Dict[str, str]]] = None
    min_value: Optional[int] = None
    max_value: Optional[int] = None
    required: bool = True

class OnboardingAnswer(BaseModel):
    question_id: str
    answer: Union[int, str, List[str]]

class OnboardingSubmission(BaseModel):
    user_id: str
    answers: List[OnboardingAnswer]

# Companion Profile Models
class CompanionTraits(BaseModel):
    energy: int = Field(ge=1, le=10)
    communication: int = Field(ge=1, le=10)
    activity: int = Field(ge=1, le=10)
    boundaries: int = Field(ge=1, le=10)
    safety: int = Field(ge=1, le=10)

class CompanionProfile(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    bio_short: str  # 1 line
    bio_long: str   # 2-3 lines
    micro_tags: List[str] = []
    traits: CompanionTraits
    vibe: str = "Available for meaningful connections"  # Today's vibe - editable
    availability: str = "Available now"
    video_url: Optional[str] = None
    price_per_hour: int = 300  # Default price
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class VibeUpdate(BaseModel):
    vibe: str
    availability: str

# Customer Models
class CustomerMood(BaseModel):
    energy: int = Field(ge=1, le=10)
    communication: int = Field(ge=1, le=10)
    activity: int = Field(ge=1, le=10)

class CustomerProfile(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    preferences: CustomerMood
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Booking Models
class BookingCreate(BaseModel):
    companion_id: str
    start_time: datetime
    duration: int  # minutes
    activity: str
    note: Optional[str] = None

class Booking(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str
    companion_id: str
    start_time: datetime
    duration: int
    activity: str
    note: Optional[str] = None
    status: str = "requested"  # requested, accepted, rejected
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class BookingWithDetails(Booking):
    customer_name: str
    companion_name: str
    companion_bio_short: Optional[str] = None
    customer_preferences: Optional[CustomerMood] = None

# --- HELPER FUNCTIONS ---

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_access_token(user_id: str, role: str) -> str:
    payload = {
        "user_id": user_id,
        "role": role,
        "exp": datetime.now(timezone.utc).timestamp() + 86400  # 24 hours
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("user_id")
        role = payload.get("role")
        
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
            
        user = await db.users.find_one({"id": user_id})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
            
        user_data = {k: v for k, v in user.items() if k not in ["_id", "password"]}
        # Handle legacy user_type field
        if "user_type" in user_data and "role" not in user_data:
            user_data["role"] = user_data.pop("user_type")
        return User(**user_data)
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

def load_onboarding_questions() -> List[OnboardingQuestion]:
    """Load 20 onboarding questions from JSON config"""
    config_path = ROOT_DIR / "onboarding_questions.json"
    
    if not config_path.exists():
        # Create comprehensive 20-question set
        default_questions = [
            {
                "id": "energy_level",
                "question_text": "What's your typical energy level throughout the day?",
                "question_type": "slider",
                "min_value": 1,
                "max_value": 10,
                "required": True
            },
            {
                "id": "communication_style",
                "question_text": "How do you prefer to communicate?",
                "question_type": "multiple_choice",
                "options": [
                    {"value": "direct", "label": "Direct and straightforward"},
                    {"value": "gentle", "label": "Gentle and nurturing"},
                    {"value": "playful", "label": "Playful and humorous"},
                    {"value": "intellectual", "label": "Deep and thoughtful"}
                ],
                "required": True
            },
            {
                "id": "preferred_activities",
                "question_text": "What activities do you enjoy most?",
                "question_type": "tags",
                "options": [
                    {"value": "coffee", "label": "Coffee chats"},
                    {"value": "walks", "label": "Walking & talking"},
                    {"value": "movies", "label": "Movies & entertainment"},
                    {"value": "games", "label": "Games & puzzles"},
                    {"value": "food", "label": "Food exploration"},
                    {"value": "art", "label": "Art & creativity"},
                    {"value": "music", "label": "Music & concerts"},
                    {"value": "books", "label": "Books & reading"},
                    {"value": "fitness", "label": "Fitness & sports"},
                    {"value": "nature", "label": "Nature & outdoors"}
                ],
                "required": True
            },
            {
                "id": "social_comfort",
                "question_text": "How comfortable are you in social situations?",
                "question_type": "slider",
                "min_value": 1,
                "max_value": 10,
                "required": True
            },
            {
                "id": "listening_style",
                "question_text": "What's your approach to listening?",
                "question_type": "multiple_choice",
                "options": [
                    {"value": "active", "label": "Active listener - ask questions"},
                    {"value": "patient", "label": "Patient - give space to speak"},
                    {"value": "empathetic", "label": "Empathetic - feel with you"},
                    {"value": "solution", "label": "Solution-focused"}
                ],
                "required": True
            },
            {
                "id": "boundary_setting",
                "question_text": "How important are clear boundaries to you?",
                "question_type": "slider",
                "min_value": 1,
                "max_value": 10,
                "required": True
            },
            {
                "id": "emotional_support",
                "question_text": "How do you provide emotional support?",
                "question_type": "multiple_choice",
                "options": [
                    {"value": "presence", "label": "Just being present"},
                    {"value": "advice", "label": "Offering advice"},
                    {"value": "distraction", "label": "Positive distraction"},
                    {"value": "validation", "label": "Validation & understanding"}
                ],
                "required": True
            },
            {
                "id": "conversation_depth",
                "question_text": "What conversation style do you prefer?",
                "question_type": "multiple_choice",
                "options": [
                    {"value": "light", "label": "Light & casual"},
                    {"value": "deep", "label": "Deep & meaningful"},
                    {"value": "mixed", "label": "Mix depending on mood"},
                    {"value": "philosophical", "label": "Philosophical & abstract"}
                ],
                "required": True
            },
            {
                "id": "conflict_handling",
                "question_text": "How do you handle disagreements?",
                "question_type": "multiple_choice",
                "options": [
                    {"value": "diplomatic", "label": "Diplomatic & peaceful"},
                    {"value": "direct", "label": "Direct but respectful"},
                    {"value": "avoidant", "label": "Prefer to avoid conflict"},
                    {"value": "collaborative", "label": "Work together to resolve"}
                ],
                "required": True
            },
            {
                "id": "humor_style",
                "question_text": "What's your sense of humor like?",
                "question_type": "tags",
                "options": [
                    {"value": "witty", "label": "Witty & clever"},
                    {"value": "silly", "label": "Silly & playful"},
                    {"value": "dry", "label": "Dry & sarcastic"},
                    {"value": "warm", "label": "Warm & kind"},
                    {"value": "storytelling", "label": "Storytelling"}
                ],
                "required": True
            },
            {
                "id": "activity_level",
                "question_text": "How active do you like to be during companionship?",
                "question_type": "slider",
                "min_value": 1,
                "max_value": 10,
                "required": True
            },
            {
                "id": "time_preference",
                "question_text": "What time of day are you most energetic?",
                "question_type": "tags",
                "options": [
                    {"value": "morning", "label": "Morning person"},
                    {"value": "afternoon", "label": "Afternoon energy"},
                    {"value": "evening", "label": "Evening vibes"},
                    {"value": "night", "label": "Night owl"},
                    {"value": "flexible", "label": "Flexible timing"}
                ],
                "required": True
            },
            {
                "id": "personal_space",
                "question_text": "How much personal space do you need?",
                "question_type": "slider",
                "min_value": 1,
                "max_value": 10,
                "required": True
            },
            {
                "id": "adventure_level",
                "question_text": "How adventurous are you?",
                "question_type": "slider",
                "min_value": 1,
                "max_value": 10,
                "required": True
            },
            {
                "id": "support_style",
                "question_text": "When someone needs support, you typically:",
                "question_type": "multiple_choice",
                "options": [
                    {"value": "listen", "label": "Listen without judgment"},
                    {"value": "encourage", "label": "Encourage & motivate"},
                    {"value": "problem_solve", "label": "Help problem-solve"},
                    {"value": "distract", "label": "Provide positive distraction"}
                ],
                "required": True
            },
            {
                "id": "cultural_interests",
                "question_text": "What cultural activities interest you?",
                "question_type": "tags",
                "options": [
                    {"value": "museums", "label": "Museums & galleries"},
                    {"value": "theater", "label": "Theater & shows"},
                    {"value": "festivals", "label": "Festivals & events"},
                    {"value": "local_culture", "label": "Local culture"},
                    {"value": "food_culture", "label": "Food culture"},
                    {"value": "history", "label": "Historical places"}
                ],
                "required": True
            },
            {
                "id": "stress_response",
                "question_text": "How do you handle stress?",
                "question_type": "multiple_choice",
                "options": [
                    {"value": "calm", "label": "Stay calm & centered"},
                    {"value": "talk", "label": "Talk it through"},
                    {"value": "activity", "label": "Physical activity"},
                    {"value": "solitude", "label": "Need some alone time"}
                ],
                "required": True
            },
            {
                "id": "learning_style",
                "question_text": "How do you like to learn new things?",
                "question_type": "multiple_choice",
                "options": [
                    {"value": "hands_on", "label": "Hands-on experience"},
                    {"value": "discussion", "label": "Through discussion"},
                    {"value": "observation", "label": "Watching & observing"},
                    {"value": "research", "label": "Research & reading"}
                ],
                "required": True
            },
            {
                "id": "social_battery",
                "question_text": "How long can you socialize before needing a break?",
                "question_type": "multiple_choice",
                "options": [
                    {"value": "short", "label": "1-2 hours (quality time)"},
                    {"value": "medium", "label": "3-4 hours (good balance)"},
                    {"value": "long", "label": "5+ hours (love socializing)"},
                    {"value": "varies", "label": "Depends on the person"}
                ],
                "required": True
            },
            {
                "id": "companion_goals",
                "question_text": "What do you hope to provide as a companion?",
                "question_type": "tags",
                "options": [
                    {"value": "friendship", "label": "Genuine friendship"},
                    {"value": "support", "label": "Emotional support"},
                    {"value": "fun", "label": "Fun & entertainment"},
                    {"value": "growth", "label": "Personal growth"},
                    {"value": "comfort", "label": "Comfort & peace"},
                    {"value": "adventure", "label": "Adventure & exploration"}
                ],
                "required": True
            }
        ]
        
        with open(config_path, 'w') as f:
            json.dump(default_questions, f, indent=2)
    
    with open(config_path, 'r') as f:
        questions_data = json.load(f)
    
    return [OnboardingQuestion(**q) for q in questions_data]

def generate_companion_profile(answers: List[OnboardingAnswer]) -> CompanionProfile:
    """Generate comprehensive companion profile from 20 onboarding answers"""
    
    # Convert answers to dict for easy lookup
    answer_dict = {answer.question_id: answer.answer for answer in answers}
    
    # Calculate traits based on answers
    energy = int(answer_dict.get("energy_level", 5))
    social_comfort = int(answer_dict.get("social_comfort", 5))
    activity_level = int(answer_dict.get("activity_level", 5))
    boundary_score = int(answer_dict.get("boundary_setting", 8))
    personal_space = int(answer_dict.get("personal_space", 5))
    
    traits = CompanionTraits(
        energy=energy,
        communication=min(social_comfort + 2, 10),
        activity=activity_level,
        boundaries=boundary_score,
        safety=max(boundary_score, 8)  # High safety baseline
    )
    
    # Generate micro_tags from various answers
    micro_tags = []
    
    # Add activity tags
    if "preferred_activities" in answer_dict:
        activities = answer_dict["preferred_activities"]
        if isinstance(activities, list):
            micro_tags.extend(activities[:4])  # Max 4 activity tags
        else:
            micro_tags.append(activities)
    
    # Add personality tags
    comm_style = answer_dict.get("communication_style", "")
    if comm_style == "playful":
        micro_tags.append("playful")
    elif comm_style == "intellectual":
        micro_tags.append("deep-thinker")
    elif comm_style == "gentle":
        micro_tags.append("nurturing")
    elif comm_style == "direct":
        micro_tags.append("straightforward")
    
    # Add energy tags
    if energy >= 8:
        micro_tags.append("high-energy")
    elif energy <= 3:
        micro_tags.append("calm")
    
    # Add humor tags
    if "humor_style" in answer_dict:
        humor = answer_dict["humor_style"]
        if isinstance(humor, list):
            micro_tags.extend(humor[:2])
        else:
            micro_tags.append(humor)
    
    # Add support style tags
    support = answer_dict.get("support_style", "")
    if support == "listen":
        micro_tags.append("great-listener")
    elif support == "encourage":
        micro_tags.append("motivator")
    elif support == "problem_solve":
        micro_tags.append("problem-solver")
    
    # Add cultural interests
    if "cultural_interests" in answer_dict:
        cultural = answer_dict["cultural_interests"]
        if isinstance(cultural, list):
            micro_tags.extend(cultural[:2])
        elif cultural:
            micro_tags.append(cultural)
    
    # Remove duplicates and limit to 8 tags
    micro_tags = list(set([tag for tag in micro_tags if tag]))[:8]
    
    # Generate bio_short (1 line)
    communication_desc = {
        "direct": "straightforward communicator",
        "gentle": "gentle and nurturing soul", 
        "playful": "playful and fun companion",
        "intellectual": "thoughtful conversationalist"
    }.get(comm_style, "genuine companion")
    
    energy_desc = "high-energy" if energy >= 7 else "calm and peaceful" if energy <= 4 else "balanced"
    
    bio_short = f"{energy_desc.capitalize()} {communication_desc} who loves {', '.join(micro_tags[:2])}."
    
    # Generate bio_long (2-3 lines)
    listening_style = answer_dict.get("listening_style", "active")
    conversation_depth = answer_dict.get("conversation_depth", "mixed")
    
    support_desc = {
        "presence": "being genuinely present with you",
        "advice": "offering thoughtful guidance", 
        "distraction": "bringing lightness and joy",
        "validation": "providing understanding and validation"
    }.get(answer_dict.get("emotional_support", "presence"), "creating meaningful connection")
    
    conversation_desc = {
        "light": "light-hearted chats",
        "deep": "deep, meaningful conversations",
        "mixed": "conversations that flow naturally from light to deep",
        "philosophical": "exploring life's big questions together"
    }.get(conversation_depth, "authentic conversations")
    
    bio_long = f"I believe in {support_desc} and enjoy {conversation_desc}. "
    bio_long += f"My approach is {listening_style} listening, and I'm passionate about {', '.join(micro_tags[:3])}. "
    bio_long += f"Whether you need someone to talk through challenges or explore new experiences, I'm here for genuine connection."
    
    return CompanionProfile(
        user_id="",  # Will be set by caller
        bio_short=bio_short,
        bio_long=bio_long,
        micro_tags=micro_tags,
        traits=traits,
        vibe="Available for meaningful connections and authentic conversation",
        availability="Available now",
        price_per_hour=250 + (energy * 10) + (len(micro_tags) * 5)  # Dynamic pricing
    )

def calculate_compatibility_score(companion_traits: CompanionTraits, customer_mood: CustomerMood) -> float:
    """Calculate compatibility score with weights: Energy 25%, Communication 25%, Activity 20%, Boundaries 20%, Safety 10%"""
    
    # Calculate similarity scores (higher = more similar)
    energy_similarity = 1 - abs(companion_traits.energy - customer_mood.energy) / 10
    comm_similarity = 1 - abs(companion_traits.communication - customer_mood.communication) / 10
    activity_similarity = 1 - abs(companion_traits.activity - customer_mood.activity) / 10
    
    # Boundaries and safety are always positive (higher = better)
    boundaries_score = companion_traits.boundaries / 10
    safety_score = companion_traits.safety / 10
    
    # Apply weights
    total_score = (
        energy_similarity * 0.25 +
        comm_similarity * 0.25 +
        activity_similarity * 0.20 +
        boundaries_score * 0.20 +
        safety_score * 0.10
    )
    
    return round(total_score, 3)

# --- API ENDPOINTS ---

@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    if user_data.role not in ["companion", "customer"]:
        raise HTTPException(status_code=400, detail="Invalid role")
    
    # Create user
    user_dict = user_data.dict()
    user_dict["password"] = hash_password(user_data.password)
    user_obj = User(**{k: v for k, v in user_dict.items() if k != "password"})
    complete_user_dict = user_obj.dict()
    complete_user_dict["password"] = user_dict["password"]
    
    await db.users.insert_one(complete_user_dict)
    
    token = create_access_token(user_obj.id, user_obj.role)
    
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=user_obj
    )

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(login_data: UserLogin):
    user_doc = await db.users.find_one({"email": login_data.email})
    
    if not user_doc or "password" not in user_doc:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    if not verify_password(login_data.password, user_doc["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    user_data = {k: v for k, v in user_doc.items() if k not in ["password", "_id"]}
    # Handle legacy user_type field
    if "user_type" in user_data and "role" not in user_data:
        user_data["role"] = user_data.pop("user_type")
    user = User(**user_data)
    token = create_access_token(user.id, user.role)
    
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=user
    )

@api_router.get("/onboarding/questions")
async def get_onboarding_questions(current_user: User = Depends(get_current_user)):
    if current_user.role != "companion":
        raise HTTPException(status_code=403, detail="Only companions can access onboarding")
    
    return load_onboarding_questions()

@api_router.post("/companions/onboard")
async def companion_onboard(
    submission: OnboardingSubmission,
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "companion":
        raise HTTPException(status_code=403, detail="Only companions can onboard")
    
    if submission.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Cannot onboard for another user")
    
    # Save onboarding answers
    answers_doc = {
        "user_id": current_user.id,
        "answers": [answer.dict() for answer in submission.answers],
        "created_at": datetime.now(timezone.utc)
    }
    await db.onboard_answers.insert_one(answers_doc)
    
    # Generate companion profile
    profile = generate_companion_profile(submission.answers)
    profile.user_id = current_user.id
    
    # Save profile
    await db.companions.insert_one(profile.dict())
    
    # Update user's onboarded status
    await db.users.update_one(
        {"id": current_user.id},
        {"$set": {"onboarded": True, "updated_at": datetime.now(timezone.utc)}}
    )
    
    return {
        "message": "Onboarding completed successfully", 
        "profile_id": profile.id,
        "user_id": current_user.id,
        "onboarded": True
    }

@api_router.get("/companions")
async def get_companions(
    energy: Optional[int] = None,
    communication: Optional[int] = None,
    activity: Optional[int] = None,
    onlyCompatible: Optional[bool] = False,
    current_user: User = Depends(get_current_user)
):
    """Get companions with optional mood filtering and compatibility scoring"""
    if current_user.role != "customer":
        raise HTTPException(status_code=403, detail="Only customers can view companions")
    
    # Get all companion profiles
    companions = await db.companions.find().to_list(100)
    
    # Process companions with scoring if mood parameters provided
    processed_companions = []
    for comp_doc in companions:
        try:
            companion = CompanionProfile(**comp_doc)
            comp_dict = companion.dict()
            
            # Calculate compatibility score if mood parameters provided
            if energy is not None and communication is not None and activity is not None:
                customer_mood = CustomerMood(
                    energy=energy,
                    communication=communication, 
                    activity=activity
                )
                score = calculate_compatibility_score(companion.traits, customer_mood)
                comp_dict["compatibility_score"] = round(score, 3)
                
                # Filter out incompatible companions if onlyCompatible=true
                if onlyCompatible and score < 0.55:
                    continue
            else:
                comp_dict["compatibility_score"] = None
            
            # Enrich with user details
            user = await db.users.find_one({"id": companion.user_id})
            if user:
                comp_dict["name"] = user["full_name"]
                comp_dict["verified"] = user.get("verified", False)
                processed_companions.append(comp_dict)
                
        except Exception as e:
            # Skip invalid companions
            continue
    
    # Sort by compatibility score if available (highest first)
    if energy is not None and communication is not None and activity is not None:
        processed_companions.sort(key=lambda x: x.get("compatibility_score", 0), reverse=True)
    
    return processed_companions

@api_router.patch("/companions/vibe")
async def update_companion_vibe(
    vibe_update: VibeUpdate,
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "companion":
        raise HTTPException(status_code=403, detail="Only companions can update vibe")
    
    result = await db.companions.update_one(
        {"user_id": current_user.id},
        {
            "$set": {
                "vibe": vibe_update.vibe,
                "availability": vibe_update.availability,
                "updated_at": datetime.now(timezone.utc)
            }
        }
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Companion profile not found")
    
    return {"message": "Vibe updated successfully"}

@api_router.post("/customer/profile")
async def create_customer_profile(
    profile: CustomerProfile,
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "customer":
        raise HTTPException(status_code=403, detail="Only customers can create customer profile")
    
    profile.user_id = current_user.id
    await db.customer_profiles.insert_one(profile.dict())
    
    return {"message": "Customer profile created", "profile_id": profile.id}

@api_router.post("/bookings", response_model=Booking)
async def create_booking(
    booking_data: BookingCreate,
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "customer":
        raise HTTPException(status_code=403, detail="Only customers can create bookings")
    
    # Verify companion exists (handle both role and user_type fields)
    companion = await db.users.find_one({
        "id": booking_data.companion_id, 
        "$or": [{"role": "companion"}, {"user_type": "companion"}]
    })
    if not companion:
        raise HTTPException(status_code=404, detail="Companion not found")
    
    # Create booking
    booking = Booking(
        customer_id=current_user.id,
        companion_id=booking_data.companion_id,
        start_time=booking_data.start_time,
        duration=booking_data.duration,
        activity=booking_data.activity,
        note=booking_data.note
    )
    
    await db.bookings.insert_one(booking.dict())
    
    return booking

@api_router.get("/bookings")
async def get_bookings(
    role: Optional[str] = None,
    user_id: Optional[str] = None,
    status: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    # Build query
    query = {}
    
    if current_user.role == "companion":
        query["companion_id"] = current_user.id
    elif current_user.role == "customer":
        query["customer_id"] = current_user.id
    
    if status:
        query["status"] = status
    
    # Get bookings
    bookings = await db.bookings.find(query).to_list(100)
    
    # Enrich with user details
    enriched_bookings = []
    for booking_doc in bookings:
        booking = Booking(**booking_doc)
        
        # Get customer and companion details
        customer = await db.users.find_one({"id": booking.customer_id})
        companion = await db.users.find_one({"id": booking.companion_id})
        companion_profile = await db.companions.find_one({"user_id": booking.companion_id})
        
        booking_with_details = BookingWithDetails(
            **booking.dict(),
            customer_name=customer["full_name"] if customer else "Unknown",
            companion_name=companion["full_name"] if companion else "Unknown",
            companion_bio_short=companion_profile["bio_short"] if companion_profile else None
        )
        
        enriched_bookings.append(booking_with_details.dict())
    
    return enriched_bookings

@api_router.patch("/bookings/{booking_id}")
async def update_booking_status(
    booking_id: str,
    status: str,
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "companion":
        raise HTTPException(status_code=403, detail="Only companions can update booking status")
    
    if status not in ["accepted", "rejected"]:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    result = await db.bookings.update_one(
        {"id": booking_id, "companion_id": current_user.id},
        {
            "$set": {
                "status": status,
                "updated_at": datetime.now(timezone.utc)
            }
        }
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    return {"message": f"Booking {status} successfully"}

@api_router.post("/bookings/{booking_id}/accept")
async def accept_booking(
    booking_id: str,
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "companion":
        raise HTTPException(status_code=403, detail="Only companions can accept bookings")
    
    result = await db.bookings.update_one(
        {"id": booking_id, "companion_id": current_user.id},
        {
            "$set": {
                "status": "accepted",
                "updated_at": datetime.now(timezone.utc)
            }
        }
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    return {"message": "Booking accepted successfully", "booking_id": booking_id, "status": "accepted"}

@api_router.get("/users/me")
async def get_current_user_profile(current_user: User = Depends(get_current_user)):
    """Get current user's profile including onboarded status"""
    return current_user

@api_router.get("/companions/me")
async def get_companion_profile(current_user: User = Depends(get_current_user)):
    """Get current companion's profile"""
    if current_user.role != "companion":
        raise HTTPException(status_code=403, detail="Only companions can access this endpoint")
    
    # Get companion profile
    profile = await db.companions.find_one({"user_id": current_user.id})
    if not profile:
        raise HTTPException(status_code=404, detail="Companion profile not found")
    
    # Remove MongoDB _id field
    profile.pop('_id', None)
    return profile

# Include the router in the main app
app.include_router(api_router)

# Add simple health check endpoint
@app.get("/")
async def health_check():
    return {"message": "Backend is working", "status": "healthy"}

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()