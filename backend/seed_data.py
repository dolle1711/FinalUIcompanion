#!/usr/bin/env python3
"""
Seed script to populate the database with sample data
"""
import asyncio
import json
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import os
from pathlib import Path
import bcrypt
from datetime import datetime, timezone
import uuid

# Load environment
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

async def seed_users():
    """Create sample users"""
    print("Creating sample users...")
    
    # Sample customers
    customers = [
        {
            "id": str(uuid.uuid4()),
            "email": "alice@example.com",
            "password": hash_password("password123"),
            "full_name": "Alice Johnson",
            "user_type": "customer",
            "created_at": datetime.now(timezone.utc),
            "is_active": True
        },
        {
            "id": str(uuid.uuid4()),
            "email": "bob@example.com", 
            "password": hash_password("password123"),
            "full_name": "Bob Wilson",
            "user_type": "customer",
            "created_at": datetime.now(timezone.utc),
            "is_active": True
        },
        {
            "id": str(uuid.uuid4()),
            "email": "carol@example.com",
            "password": hash_password("password123"),
            "full_name": "Carol Davis",
            "user_type": "customer", 
            "created_at": datetime.now(timezone.utc),
            "is_active": True
        }
    ]
    
    # Sample companions
    companions = [
        {
            "id": str(uuid.uuid4()),
            "email": "emma@example.com",
            "password": hash_password("password123"),
            "full_name": "Emma Thompson",
            "user_type": "companion",
            "created_at": datetime.now(timezone.utc),
            "is_active": True
        },
        {
            "id": str(uuid.uuid4()),
            "email": "david@example.com",
            "password": hash_password("password123"), 
            "full_name": "David Chen",
            "user_type": "companion",
            "created_at": datetime.now(timezone.utc),
            "is_active": True
        },
        {
            "id": str(uuid.uuid4()),
            "email": "sophia@example.com",
            "password": hash_password("password123"),
            "full_name": "Sophia Rodriguez", 
            "user_type": "companion",
            "created_at": datetime.now(timezone.utc),
            "is_active": True
        }
    ]
    
    all_users = customers + companions
    
    # Clear existing users
    await db.users.delete_many({})
    
    # Insert new users
    await db.users.insert_many(all_users)
    print(f"Created {len(all_users)} users ({len(customers)} customers, {len(companions)} companions)")
    
    return companions

async def seed_companion_profiles(companions):
    """Create sample companion profiles"""
    print("Creating companion profiles...")
    
    profiles = [
        {
            "id": str(uuid.uuid4()),
            "companion_id": companions[0]["id"],  # Emma
            "vibe_description": "A high-energy companion who brings dynamic enthusiasm and positive vibes to every interaction. Always ready for engaging conversations and meaningful connections.",
            "session_vibe": "Expect animated discussions, creative activities, and an atmosphere filled with warmth and genuine interest in your wellbeing.",
            "activities": ["conversation", "creative", "learning", "games"],
            "safety_line": "Your comfort and boundaries are my top priority. I create a safe space where you can be yourself completely.",
            "one_line_summary": "Energetic creative companion perfect for adventure, learning, and deep meaningful conversations.",
            "energy_score": 9,
            "communication_score": 8,
            "activity_score": 9,
            "boundaries_score": 9,
            "safety_score": 10,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        },
        {
            "id": str(uuid.uuid4()),
            "companion_id": companions[1]["id"],  # David
            "vibe_description": "A calm and centered companion who brings steady presence and thoughtful insights to every interaction. Perfect for those seeking peace and genuine connection.", 
            "session_vibe": "Expect thoughtful conversations, mindful presence, and a peaceful atmosphere where deep reflection and personal growth flourish.",
            "activities": ["conversation", "mindfulness", "learning", "nature"],
            "safety_line": "I prioritize creating a judgment-free zone where you feel completely safe to explore your thoughts and feelings.",
            "one_line_summary": "Peaceful mindful companion perfect for deep connection, personal growth, and tranquil conversations.",
            "energy_score": 5,
            "communication_score": 9,
            "activity_score": 6,
            "boundaries_score": 10, 
            "safety_score": 10,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        },
        {
            "id": str(uuid.uuid4()),
            "companion_id": companions[2]["id"],  # Sophia
            "vibe_description": "A warm and balanced companion who adapts beautifully to your energy while bringing her own genuine enthusiasm and empathetic presence.",
            "session_vibe": "Expect a perfect blend of energy and calm, engaging activities matched to your mood, and authentic connection that feels natural and effortless.",
            "activities": ["conversation", "creative", "wellness", "games", "relaxation"],
            "safety_line": "Building trust is essential to me. I ensure every interaction respects your boundaries and creates a space for authentic connection.",
            "one_line_summary": "Balanced adaptable companion perfect for any mood - from exciting adventures to peaceful relaxation.",
            "energy_score": 7,
            "communication_score": 9,
            "activity_score": 8,
            "boundaries_score": 9,
            "safety_score": 9,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        }
    ]
    
    # Clear existing profiles
    await db.companion_profiles.delete_many({})
    
    # Insert profiles
    await db.companion_profiles.insert_many(profiles)
    print(f"Created {len(profiles)} companion profiles")

async def seed_onboarding_responses(companions):
    """Create sample onboarding responses"""
    print("Creating onboarding responses...")
    
    responses = [
        {
            "companion_id": companions[0]["id"],  # Emma
            "answers": [
                {"question_id": "energy_level", "answer": 9},
                {"question_id": "communication_style", "answer": "playful"},
                {"question_id": "preferred_activities", "answer": ["conversation", "creative", "learning", "games"]},
                {"question_id": "social_comfort_level", "answer": 9},
                {"question_id": "preferred_session_length", "answer": "medium"}
            ],
            "completed_at": datetime.now(timezone.utc)
        },
        {
            "companion_id": companions[1]["id"],  # David
            "answers": [
                {"question_id": "energy_level", "answer": 5},
                {"question_id": "communication_style", "answer": "intellectual"},
                {"question_id": "preferred_activities", "answer": ["conversation", "learning", "relaxation"]},
                {"question_id": "social_comfort_level", "answer": 7},
                {"question_id": "preferred_session_length", "answer": "long"}
            ],
            "completed_at": datetime.now(timezone.utc)
        },
        {
            "companion_id": companions[2]["id"],  # Sophia
            "answers": [
                {"question_id": "energy_level", "answer": 7},
                {"question_id": "communication_style", "answer": "gentle"},
                {"question_id": "preferred_activities", "answer": ["conversation", "creative", "wellness"]},
                {"question_id": "social_comfort_level", "answer": 8},
                {"question_id": "preferred_session_length", "answer": "flexible"}
            ],
            "completed_at": datetime.now(timezone.utc)
        }
    ]
    
    # Clear existing responses
    await db.onboarding_responses.delete_many({})
    
    # Insert responses
    await db.onboarding_responses.insert_many(responses)
    print(f"Created {len(responses)} onboarding responses")

async def main():
    """Main seeding function"""
    print("Starting database seeding...")
    print("=" * 50)
    
    try:
        # Seed users first
        companions = await seed_users()
        
        # Seed companion profiles
        await seed_companion_profiles(companions)
        
        # Seed onboarding responses
        await seed_onboarding_responses(companions)
        
        print("=" * 50)
        print("✅ Database seeding completed successfully!")
        print("\nSample accounts created:")
        print("Customers:")
        print("  - alice@example.com / password123")
        print("  - bob@example.com / password123") 
        print("  - carol@example.com / password123")
        print("\nCompanions:")
        print("  - emma@example.com / password123")
        print("  - david@example.com / password123")
        print("  - sophia@example.com / password123")
        
    except Exception as e:
        print(f"❌ Error during seeding: {e}")
        
    finally:
        client.close()

if __name__ == "__main__":
    asyncio.run(main())