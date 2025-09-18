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
app = FastAPI(title="CompanionMatch - Professional", version="2.0.0")
api_router = APIRouter(prefix="/api")

# Security
security = HTTPBearer()

# --- PROFESSIONAL MODELS ---

class UserType(str):
    COMPANION = "companion"
    CUSTOMER = "customer"

class UserBase(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    full_name: str
    user_type: str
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

# Professional Companion Profile Models
class CompanionProfile(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    companion_id: str
    vibe_description: str
    session_vibe: str
    activities: List[str]
    safety_line: str = "Your comfort and boundaries are my top priority."
    one_line_summary: str
    personality_tags: List[str] = []
    interests: List[str] = []
    primary_scene: Optional[str] = None
    secondary_scene: Optional[str] = None
    split_percentage: Optional[int] = 70
    energy_score: int = 7
    communication_score: int = 7
    activity_score: int = 7
    boundaries_score: int = 9
    safety_score: int = 9
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class OnboardingData(BaseModel):
    companion_id: str
    vibe_description: str
    session_vibe: str
    activities: List[str]
    primary_scene: str
    secondary_scene: Optional[str] = None
    split_percentage: int = 70
    personality_tags: List[str] = []

# Professional Booking Models
class BookingRequest(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str
    companion_id: str
    mood_context: Dict[str, int]
    message: str
    duration: Optional[int] = 60
    status: str = "pending"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# --- HELPER FUNCTIONS ---

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_access_token(user_id: str, user_type: str) -> str:
    payload = {
        "user_id": user_id,
        "user_type": user_type,
        "exp": datetime.now(timezone.utc).timestamp() + 86400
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
            
        return User(**{k: v for k, v in user.items() if k != "_id" and k != "password"})
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

def generate_professional_profile(onboarding_data: OnboardingData) -> CompanionProfile:
    """Generate professional companion profile from onboarding data"""
    
    # Generate personality tags based on scenes and activities
    personality_tags = []
    
    scene_tags = {
        'movies': ['Film Enthusiast', 'Creative Soul', 'Story Lover'],
        'music': ['Music Lover', 'Artistic', 'Culturally Rich'],
        'games': ['Strategic Thinker', 'Interactive', 'Fun-loving'],
        'books': ['Intellectual', 'Deep Thinker', 'Knowledge Seeker'],
        'street': ['Food Explorer', 'Casual Vibe', 'Local Expert'],
        'explore': ['Adventurous', 'Curious Explorer', 'Outdoor Enthusiast']
    }
    
    if onboarding_data.primary_scene in scene_tags:
        personality_tags.extend(scene_tags[onboarding_data.primary_scene])
    
    if onboarding_data.secondary_scene in scene_tags:
        personality_tags.extend(scene_tags[onboarding_data.secondary_scene][:2])
    
    # Add activity-based tags
    activity_tags = {
        'conversation': 'Great Conversationalist',
        'creative': 'Creative Soul',
        'games': 'Playful',
        'coffee': 'Coffee Enthusiast',
        'startup': 'Business Minded',
        'chat': 'Easy-going',
        'walk': 'Active Lifestyle',
        'evening': 'Flexible Schedule',
        'chill': 'Relaxed Vibe'
    }
    
    for activity in onboarding_data.activities:
        if activity.lower() in activity_tags:
            personality_tags.append(activity_tags[activity.lower()])
    
    # Generate scores based on scenes
    energy_score = 8 if onboarding_data.primary_scene in ['games', 'explore'] else 6
    communication_score = 9 if onboarding_data.primary_scene in ['books', 'movies'] else 7
    activity_score = len(onboarding_data.activities) + 4
    
    return CompanionProfile(
        companion_id=onboarding_data.companion_id,
        vibe_description=onboarding_data.vibe_description,
        session_vibe=onboarding_data.session_vibe,
        activities=onboarding_data.activities,
        one_line_summary=f"Perfect companion for {onboarding_data.primary_scene} and meaningful connections",
        personality_tags=list(set(personality_tags))[:8],  # Unique tags, max 8
        interests=[onboarding_data.primary_scene, onboarding_data.secondary_scene] if onboarding_data.secondary_scene else [onboarding_data.primary_scene],
        primary_scene=onboarding_data.primary_scene,
        secondary_scene=onboarding_data.secondary_scene,
        split_percentage=onboarding_data.split_percentage,
        energy_score=min(energy_score, 10),
        communication_score=min(communication_score, 10),
        activity_score=min(activity_score, 10),
        boundaries_score=9,
        safety_score=9
    )

# --- PROFESSIONAL API ENDPOINTS ---

@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate):
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    if user_data.user_type not in ["companion", "customer"]:
        raise HTTPException(status_code=400, detail="Invalid user type")
    
    # Create user with proper password handling
    user_dict = user_data.dict()
    user_dict["password"] = hash_password(user_data.password)
    
    user_obj = User(**{k: v for k, v in user_dict.items() if k != "password"})
    complete_user_dict = user_obj.dict()
    complete_user_dict["password"] = user_dict["password"]
    
    await db.users.insert_one(complete_user_dict)
    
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
    
    user_data = {k: v for k, v in user_doc.items() if k != "password" and k != "_id"}
    user = User(**user_data)
    token = create_access_token(user.id, user.user_type)
    
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=user
    )

@api_router.get("/onboarding/status")
async def get_onboarding_status(current_user: User = Depends(get_current_user)):
    if current_user.user_type != "companion":
        raise HTTPException(status_code=403, detail="Only companions can check onboarding status")
    
    profile = await db.companion_profiles.find_one({"companion_id": current_user.id})
    
    return {
        "completed": profile is not None,
        "has_profile": profile is not None
    }

@api_router.post("/onboarding/submit")
async def submit_onboarding(
    onboarding_data: OnboardingData,
    current_user: User = Depends(get_current_user)
):
    if current_user.user_type != "companion":
        raise HTTPException(status_code=403, detail="Only companions can submit onboarding")
    
    if onboarding_data.companion_id != current_user.id:
        raise HTTPException(status_code=403, detail="Cannot submit onboarding for another user")
    
    # Generate professional profile
    profile = generate_professional_profile(onboarding_data)
    
    # Save to database
    await db.companion_profiles.insert_one(profile.dict())
    
    return {"message": "Profile created successfully", "profile_id": profile.id}

@api_router.get("/companions/profiles", response_model=List[CompanionProfile])
async def get_companion_profiles(current_user: User = Depends(get_current_user)):
    if current_user.user_type != "customer":
        raise HTTPException(status_code=403, detail="Only customers can view companion profiles")
    
    profiles = await db.companion_profiles.find().to_list(100)
    return [CompanionProfile(**profile) for profile in profiles]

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
    response: str,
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