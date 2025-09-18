from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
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
app = FastAPI(title="Companion Matching App", version="1.0.0")
api_router = APIRouter(prefix="/api")

# Security
security = HTTPBearer()

# --- MODELS ---

# User Models
class UserType(str):
    COMPANION = "companion"
    CUSTOMER = "customer"

class UserBase(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    full_name: str
    user_type: str  # "companion" or "customer"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_active: bool = True

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    user_type: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(UserBase):
    pass

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: User

# Onboarding Question Models
class QuestionOption(BaseModel):
    value: str
    label: str

class OnboardingQuestion(BaseModel):
    id: str
    question_text: str
    question_type: str  # "slider", "multiple_choice", "tags"
    options: Optional[List[QuestionOption]] = None
    min_value: Optional[int] = None
    max_value: Optional[int] = None
    required: bool = True

class OnboardingAnswer(BaseModel):
    question_id: str
    answer: Any  # Can be int, str, or List[str] depending on question type

class OnboardingResponse(BaseModel):
    companion_id: str
    answers: List[OnboardingAnswer]
    completed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Companion Profile Models
class CompanionProfile(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    companion_id: str
    vibe_description: str
    session_vibe: str
    activities: List[str]
    safety_line: str
    one_line_summary: str
    personality_tags: Optional[List[str]] = []
    interests: Optional[List[str]] = []
    availability: Optional[List[str]] = []
    session_length_preference: Optional[str] = "medium"
    support_style: Optional[str] = "listening"
    humor_style: Optional[str] = "warm"
    energy_score: int  # 1-10
    communication_score: int  # 1-10
    activity_score: int  # 1-10
    boundaries_score: int  # 1-10
    safety_score: int  # 1-10
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Customer Models
class CustomerMood(BaseModel):
    energy_preference: int  # 1-10
    communication_preference: int  # 1-10
    activity_preference: int  # 1-10

class BookingRequest(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str
    companion_id: str
    mood_context: CustomerMood
    message: Optional[str] = None
    status: str = "pending"  # "pending", "accepted", "declined", "completed"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Match Explanation Model
class MatchExplanation(BaseModel):
    companion_id: str
    customer_mood: CustomerMood
    compatibility_score: float
    explanation: str
    score_breakdown: Dict[str, float]

# --- HELPER FUNCTIONS ---

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_access_token(user_id: str, user_type: str) -> str:
    payload = {
        "user_id": user_id,
        "user_type": user_type,
        "exp": datetime.now(timezone.utc).timestamp() + 86400  # 24 hours
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("user_id")
        user_type = payload.get("user_type")
        
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
            
        user = await db.users.find_one({"id": user_id, "is_active": True})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
            
        return User(**user)
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

def load_onboarding_questions() -> List[OnboardingQuestion]:
    """Load onboarding questions from JSON config"""
    config_path = ROOT_DIR / "onboarding_questions.json"
    if not config_path.exists():
        # Create default questions if file doesn't exist
        default_questions = [
            {
                "id": "energy_level",
                "question_text": "How would you describe your typical energy level?",
                "question_type": "slider",
                "min_value": 1,
                "max_value": 10,
                "required": True
            },
            {
                "id": "communication_style", 
                "question_text": "What's your preferred communication style?",
                "question_type": "multiple_choice",
                "options": [
                    {"value": "direct", "label": "Direct and straightforward"},
                    {"value": "gentle", "label": "Gentle and nurturing"},
                    {"value": "playful", "label": "Playful and humorous"},
                    {"value": "intellectual", "label": "Deep and intellectual"}
                ],
                "required": True
            },
            {
                "id": "preferred_activities",
                "question_text": "What activities do you enjoy most?",
                "question_type": "tags",
                "options": [
                    {"value": "conversation", "label": "Deep conversation"},
                    {"value": "games", "label": "Games & puzzles"},
                    {"value": "creative", "label": "Creative activities"},
                    {"value": "physical", "label": "Physical activities"},
                    {"value": "learning", "label": "Learning together"}
                ],
                "required": True
            }
        ]
        
        with open(config_path, 'w') as f:
            json.dump(default_questions, f, indent=2)
    
    with open(config_path, 'r') as f:
        questions_data = json.load(f)
    
    return [OnboardingQuestion(**q) for q in questions_data]

def generate_profile_from_answers(answers: List[OnboardingAnswer]) -> Dict[str, Any]:
    """Generate comprehensive companion profile from onboarding answers"""
    answer_dict = {answer.question_id: answer.answer for answer in answers}
    
    # Extract key scores
    energy_score = answer_dict.get("energy_level", 5)
    social_comfort = answer_dict.get("social_comfort_level", 5)
    boundary_score = answer_dict.get("boundary_flexibility", 8)
    cultural_sensitivity = answer_dict.get("cultural_sensitivity", 8)
    
    # Communication style mapping
    comm_styles = {
        "direct": 8,
        "gentle": 6, 
        "playful": 9,
        "intellectual": 7
    }
    communication_score = comm_styles.get(answer_dict.get("communication_style"), 6)
    
    # Session length preference
    session_length = answer_dict.get("preferred_session_length", "medium")
    
    # Support style
    support_style = answer_dict.get("emotional_support_style", "listening")
    
    # Activity preferences
    activities = answer_dict.get("preferred_activities", [])
    if isinstance(activities, str):
        activities = [activities]
    
    # Interest areas
    interests = answer_dict.get("interest_areas", [])
    if isinstance(interests, str):
        interests = [interests]
    
    # Availability
    availability = answer_dict.get("availability_preference", [])
    if isinstance(availability, str):
        availability = [availability]
    
    # Personal growth focus
    growth_focus = answer_dict.get("personal_growth_focus", [])
    if isinstance(growth_focus, str):
        growth_focus = [growth_focus]
    
    # Humor style
    humor_style = answer_dict.get("humor_style", "warm")
    
    # Session atmosphere
    session_atmosphere = answer_dict.get("session_atmosphere", "balanced")
    
    # Generate rich personality tags
    personality_tags = []
    
    # Energy-based tags
    if energy_score >= 8:
        personality_tags.extend(["High Energy", "Dynamic", "Enthusiastic"])
    elif energy_score >= 6:
        personality_tags.extend(["Balanced Energy", "Adaptable"])
    else:
        personality_tags.extend(["Calm", "Peaceful", "Grounding"])
    
    # Communication-based tags
    comm_tag_map = {
        "direct": "Direct Communicator",
        "gentle": "Gentle & Nurturing", 
        "playful": "Playful & Fun",
        "intellectual": "Deep Thinker"
    }
    if answer_dict.get("communication_style") in comm_tag_map:
        personality_tags.append(comm_tag_map[answer_dict.get("communication_style")])
        
    # Support style tags
    support_tag_map = {
        "listening": "Great Listener",
        "advice": "Problem Solver",
        "distraction": "Mood Lifter", 
        "empathy": "Highly Empathetic"
    }
    if support_style in support_tag_map:
        personality_tags.append(support_tag_map[support_style])
    
    # Humor tags
    humor_tag_map = {
        "witty": "Witty & Clever",
        "silly": "Playful & Silly",
        "dry": "Dry Humor",
        "warm": "Warm & Kind",
        "storytelling": "Great Storyteller"
    }
    if humor_style in humor_tag_map:
        personality_tags.append(humor_tag_map[humor_style])
    
    # Session atmosphere tags
    atmosphere_tag_map = {
        "calm": "Peaceful Presence",
        "energetic": "Energizing",
        "cozy": "Cozy & Intimate",
        "professional": "Professional",
        "spontaneous": "Spontaneous"
    }
    if session_atmosphere in atmosphere_tag_map:
        personality_tags.append(atmosphere_tag_map[session_atmosphere])
    
    # Interest-based tags
    for interest in interests[:3]:  # Top 3 interests
        interest_tags = {
            "technology": "Tech Enthusiast",
            "arts": "Creative Soul", 
            "wellness": "Wellness Focused",
            "travel": "Travel Lover",
            "books": "Book Lover",
            "music": "Music Lover",
            "food": "Foodie",
            "nature": "Nature Lover",
            "spirituality": "Spiritually Minded",
            "business": "Business Minded"
        }
        if interest in interest_tags:
            personality_tags.append(interest_tags[interest])
    
    # Activity score calculation
    activity_score = min(len(activities) + 3, 10)
    
    # Generate rich descriptions
    energy_desc = "high-energy" if energy_score >= 7 else "calm and centered"
    support_desc = {
        "listening": "an excellent listener who creates safe space for sharing",
        "advice": "a thoughtful advisor who helps solve problems together", 
        "distraction": "a mood-lifter who brings positivity and light",
        "empathy": "a deeply empathetic presence who truly understands"
    }.get(support_style, "a supportive companion")
    
    vibe_description = f"A {energy_desc} companion who is {support_desc}. Passionate about {', '.join(interests[:2]) if interests else 'meaningful connections'} and brings {session_atmosphere} energy to every interaction."
    
    session_vibe = f"Expect {session_atmosphere} sessions with a focus on {', '.join(activities[:2]) if activities else 'meaningful conversation'}. I specialize in {support_style} and create an atmosphere that's perfect for {', '.join(growth_focus[:2]) if growth_focus else 'personal connection'}."
    
    one_line_summary = f"{comm_tag_map.get(answer_dict.get('communication_style', ''), 'Thoughtful')} companion specializing in {support_desc.split(' who ')[0]} - perfect for {session_length} sessions."
    
    return {
        "vibe_description": vibe_description,
        "session_vibe": session_vibe,
        "activities": activities,
        "safety_line": "Your comfort and boundaries are my top priority. I maintain high standards for safety and respect.",
        "one_line_summary": one_line_summary,
        "personality_tags": personality_tags[:8],  # Limit to 8 tags
        "interests": interests,
        "availability": availability,
        "session_length_preference": session_length,
        "support_style": support_style,
        "humor_style": humor_style,
        "energy_score": int(energy_score),
        "communication_score": int(communication_score),
        "activity_score": int(activity_score),
        "boundaries_score": int(boundary_score),
        "safety_score": int(cultural_sensitivity)
    }

def calculate_compatibility_score(companion_profile: CompanionProfile, customer_mood: CustomerMood) -> tuple[float, Dict[str, float]]:
    """Calculate compatibility score with weighted factors"""
    # Weights
    weights = {
        "energy": 0.25,
        "communication": 0.25,
        "activity": 0.20,
        "boundaries": 0.20,
        "safety": 0.10
    }
    
    # Calculate individual scores (higher = better match)
    energy_match = 1 - abs(companion_profile.energy_score - customer_mood.energy_preference) / 10
    comm_match = 1 - abs(companion_profile.communication_score - customer_mood.communication_preference) / 10
    activity_match = 1 - abs(companion_profile.activity_score - customer_mood.activity_preference) / 10
    
    # Boundaries and safety are always positive factors
    boundaries_score = companion_profile.boundaries_score / 10
    safety_score = companion_profile.safety_score / 10
    
    # Weighted total
    individual_scores = {
        "energy": energy_match,
        "communication": comm_match,
        "activity": activity_match,
        "boundaries": boundaries_score,
        "safety": safety_score
    }
    
    total_score = sum(score * weights[category] for category, score in individual_scores.items())
    
    return total_score, individual_scores

# --- API ENDPOINTS ---

@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Validate user type
    if user_data.user_type not in ["companion", "customer"]:
        raise HTTPException(status_code=400, detail="Invalid user type")
    
    # Create user
    user_dict = user_data.dict()
    user_dict["password"] = hash_password(user_data.password)
    
    # Create user object (this will generate UUID and other fields)
    user_obj = User(**{k: v for k, v in user_dict.items() if k != "password"})
    
    # Get the complete user data with all fields from the User object
    complete_user_dict = user_obj.dict()
    complete_user_dict["password"] = user_dict["password"]  # Add back the password
    
    # Insert complete user data to database
    await db.users.insert_one(complete_user_dict)
    
    # Create token
    token = create_access_token(user_obj.id, user_obj.user_type)
    
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=user_obj
    )

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(login_data: UserLogin):
    user_doc = await db.users.find_one({"email": login_data.email, "is_active": True})
    
    if not user_doc:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    if "password" not in user_doc:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    if not verify_password(login_data.password, user_doc["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Remove password from user data before creating User object
    user_data = {k: v for k, v in user_doc.items() if k != "password" and k != "_id"}
    user = User(**user_data)
    token = create_access_token(user.id, user.user_type)
    
    return TokenResponse(
        access_token=token,
        token_type="bearer", 
        user=user
    )

@api_router.get("/onboarding/questions", response_model=List[OnboardingQuestion])
async def get_onboarding_questions(current_user: User = Depends(get_current_user)):
    if current_user.user_type != "companion":
        raise HTTPException(status_code=403, detail="Only companions can access onboarding")
    
    return load_onboarding_questions()

@api_router.get("/onboarding/status")
async def get_onboarding_status(current_user: User = Depends(get_current_user)):
    if current_user.user_type != "companion":
        raise HTTPException(status_code=403, detail="Only companions can check onboarding status")
    
    # Check if companion has a profile
    profile = await db.companion_profiles.find_one({"companion_id": current_user.id})
    
    return {
        "completed": profile is not None,
        "has_profile": profile is not None
    }

class CompanionMoodUpdate(BaseModel):
    energy_score: int = Field(ge=1, le=10)
    communication_score: int = Field(ge=1, le=10)
    activity_score: int = Field(ge=1, le=10)

@api_router.put("/companion/update-mood")
async def update_companion_mood(
    mood_update: CompanionMoodUpdate,
    current_user: User = Depends(get_current_user)
):
    if current_user.user_type != "companion":
        raise HTTPException(status_code=403, detail="Only companions can update their mood")
    
    # Update companion profile with new mood scores
    result = await db.companion_profiles.update_one(
        {"companion_id": current_user.id},
        {
            "$set": {
                "energy_score": mood_update.energy_score,
                "communication_score": mood_update.communication_score,
                "activity_score": mood_update.activity_score,
                "updated_at": datetime.now(timezone.utc)
            }
        }
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Companion profile not found")
    
    return {"message": "Mood updated successfully"}

@api_router.post("/onboarding/submit")
async def submit_onboarding(
    response_data: OnboardingResponse,
    current_user: User = Depends(get_current_user)
):
    if current_user.user_type != "companion":
        raise HTTPException(status_code=403, detail="Only companions can submit onboarding")
    
    if response_data.companion_id != current_user.id:
        raise HTTPException(status_code=403, detail="Cannot submit onboarding for another user")
    
    # Save onboarding response
    await db.onboarding_responses.insert_one(response_data.dict())
    
    # Generate profile
    profile_data = generate_profile_from_answers(response_data.answers)
    profile_data["companion_id"] = current_user.id
    
    profile = CompanionProfile(**profile_data)
    await db.companion_profiles.insert_one(profile.dict())
    
    return {"message": "Onboarding completed successfully", "profile_id": profile.id}

@api_router.get("/companions/profiles", response_model=List[CompanionProfile])
async def get_companion_profiles(current_user: User = Depends(get_current_user)):
    if current_user.user_type != "customer":
        raise HTTPException(status_code=403, detail="Only customers can view companion profiles")
    
    profiles = await db.companion_profiles.find().to_list(100)
    return [CompanionProfile(**profile) for profile in profiles]

@api_router.post("/matching/find-matches", response_model=List[MatchExplanation])
async def find_matches(
    customer_mood: CustomerMood,
    current_user: User = Depends(get_current_user)
):
    if current_user.user_type != "customer":
        raise HTTPException(status_code=403, detail="Only customers can find matches")
    
    # Get all companion profiles
    profiles = await db.companion_profiles.find().to_list(100)
    matches = []
    
    for profile_doc in profiles:
        profile = CompanionProfile(**profile_doc)
        score, breakdown = calculate_compatibility_score(profile, customer_mood)
        
        # Only include good matches (score > 0.6)
        if score > 0.6:
            explanation = f"Great match! You both align well on energy levels and communication style. Compatibility score: {score:.1%}"
            
            matches.append(MatchExplanation(
                companion_id=profile.companion_id,
                customer_mood=customer_mood,
                compatibility_score=score,
                explanation=explanation,
                score_breakdown=breakdown
            ))
    
    # Sort by compatibility score
    matches.sort(key=lambda x: x.compatibility_score, reverse=True)
    return matches[:5]  # Return top 5 matches

@api_router.post("/bookings/request", response_model=BookingRequest)
async def create_booking_request(
    booking_data: BookingRequest,
    current_user: User = Depends(get_current_user)
):
    if current_user.user_type != "customer":
        raise HTTPException(status_code=403, detail="Only customers can create booking requests")
    
    if booking_data.customer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Cannot create booking for another user")
    
    # Verify companion exists
    companion = await db.users.find_one({"id": booking_data.companion_id, "user_type": "companion"})
    if not companion:
        raise HTTPException(status_code=404, detail="Companion not found")
    
    await db.booking_requests.insert_one(booking_data.dict())
    return booking_data

@api_router.get("/bookings/pending", response_model=List[BookingRequest])
async def get_pending_bookings(current_user: User = Depends(get_current_user)):
    if current_user.user_type != "companion":
        raise HTTPException(status_code=403, detail="Only companions can view pending bookings")
    
    bookings = await db.booking_requests.find({
        "companion_id": current_user.id,
        "status": "pending"
    }).to_list(100)
    
    return [BookingRequest(**booking) for booking in bookings]

@api_router.get("/bookings/all")
async def get_all_bookings(current_user: User = Depends(get_current_user)):
    if current_user.user_type == "companion":
        bookings = await db.booking_requests.find({
            "companion_id": current_user.id
        }).to_list(100)
    elif current_user.user_type == "customer":
        bookings = await db.booking_requests.find({
            "customer_id": current_user.id
        }).to_list(100)
    else:
        raise HTTPException(status_code=403, detail="Invalid user type")
    
    # Enrich bookings with user details
    enriched_bookings = []
    for booking in bookings:
        # Remove MongoDB _id field and convert to dict properly
        booking_dict = {k: v for k, v in booking.items() if k != "_id"}
        
        # Get customer details
        customer = await db.users.find_one({"id": booking["customer_id"]})
        booking_dict["customer_name"] = customer["full_name"] if customer else "Unknown Customer"
        
        # Get companion details  
        companion = await db.users.find_one({"id": booking["companion_id"]})
        booking_dict["companion_name"] = companion["full_name"] if companion else "Unknown Companion"
        
        # Ensure datetime fields are serializable
        if "created_at" in booking_dict and hasattr(booking_dict["created_at"], "isoformat"):
            booking_dict["created_at"] = booking_dict["created_at"].isoformat()
        
        enriched_bookings.append(booking_dict)
    
    return enriched_bookings

@api_router.put("/bookings/{booking_id}/respond")
async def respond_to_booking(
    booking_id: str,
    response: str,  # "accepted" or "declined"
    current_user: User = Depends(get_current_user)
):
    if current_user.user_type != "companion":
        raise HTTPException(status_code=403, detail="Only companions can respond to bookings")
    
    if response not in ["accepted", "declined"]:
        raise HTTPException(status_code=400, detail="Invalid response")
    
    result = await db.booking_requests.update_one(
        {"id": booking_id, "companion_id": current_user.id},
        {"$set": {"status": response}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    return {"message": f"Booking {response} successfully"}

@api_router.get("/explain-match")
async def explain_match(
    companion_id: str,
    energy_pref: int,
    comm_pref: int,
    activity_pref: int,
    current_user: User = Depends(get_current_user)
):
    profile_doc = await db.companion_profiles.find_one({"companion_id": companion_id})
    if not profile_doc:
        raise HTTPException(status_code=404, detail="Companion profile not found")
    
    profile = CompanionProfile(**profile_doc)
    customer_mood = CustomerMood(
        energy_preference=energy_pref,
        communication_preference=comm_pref,
        activity_preference=activity_pref
    )
    
    score, breakdown = calculate_compatibility_score(profile, customer_mood)
    
    explanation = f"This match scored {score:.1%} compatibility based on: "
    details = []
    
    if breakdown["energy"] > 0.8:
        details.append("excellent energy alignment")
    if breakdown["communication"] > 0.8:
        details.append("great communication compatibility")
    if breakdown["activity"] > 0.8:
        details.append("shared activity interests")
    
    if not details:
        details.append("balanced overall compatibility")
    
    explanation += ", ".join(details) + "."
    
    return MatchExplanation(
        companion_id=companion_id,
        customer_mood=customer_mood,
        compatibility_score=score,
        explanation=explanation,
        score_breakdown=breakdown
    )

# Include the router in the main app
app.include_router(api_router)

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