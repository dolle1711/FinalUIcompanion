#!/usr/bin/env python3
"""
Comprehensive seed data for CompanionMatch MVP
Creates 3 companions and 3 customers with complete profiles and sample bookings
"""
import asyncio
import json
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import os
from pathlib import Path
import bcrypt
from datetime import datetime, timezone, timedelta
import uuid

# Load environment
ROOT_DIR = Path(__file__).parent / "backend"
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

async def clear_all_data():
    """Clear all existing data"""
    print("🗑️  Clearing existing data...")
    await db.users.delete_many({})
    await db.companions.delete_many({})
    await db.customer_profiles.delete_many({})
    await db.onboard_answers.delete_many({})
    await db.bookings.delete_many({})
    print("✅ All data cleared")

async def create_users():
    """Create 3 customers and 3 companions"""
    print("👥 Creating users...")
    
    # Create customers
    customers = [
        {
            "id": str(uuid.uuid4()),
            "email": "priya.customer@test.com",
            "password": hash_password("password123"),
            "full_name": "Priya Sharma",
            "role": "customer",
            "verified": True,
            "created_at": datetime.now(timezone.utc)
        },
        {
            "id": str(uuid.uuid4()),
            "email": "arjun.customer@test.com",
            "password": hash_password("password123"),
            "full_name": "Arjun Patel",
            "role": "customer",
            "verified": True,
            "created_at": datetime.now(timezone.utc)
        },
        {
            "id": str(uuid.uuid4()),
            "email": "sneha.customer@test.com",
            "password": hash_password("password123"),
            "full_name": "Sneha Gupta",
            "role": "customer",
            "verified": True,
            "created_at": datetime.now(timezone.utc)
        }
    ]
    
    # Create companions
    companions = [
        {
            "id": str(uuid.uuid4()),
            "email": "riya.companion@test.com",
            "password": hash_password("password123"),
            "full_name": "Riya Singh",
            "role": "companion",
            "verified": True,
            "created_at": datetime.now(timezone.utc)
        },
        {
            "id": str(uuid.uuid4()),
            "email": "samir.companion@test.com",
            "password": hash_password("password123"),
            "full_name": "Samir Joshi",
            "role": "companion",
            "verified": True,
            "created_at": datetime.now(timezone.utc)
        },
        {
            "id": str(uuid.uuid4()),
            "email": "asha.companion@test.com",
            "password": hash_password("password123"),
            "full_name": "Asha Reddy",
            "role": "companion",
            "verified": True,
            "created_at": datetime.now(timezone.utc)
        }
    ]
    
    all_users = customers + companions
    await db.users.insert_many(all_users)
    
    print(f"✅ Created {len(customers)} customers and {len(companions)} companions")
    return customers, companions

async def create_companion_profiles(companions):
    """Create comprehensive companion profiles"""
    print("🎭 Creating companion profiles...")
    
    profiles = [
        {
            "id": str(uuid.uuid4()),
            "user_id": companions[0]["id"],  # Riya
            "bio_short": "High-energy playful companion who loves coffee chats and creative activities.",
            "bio_long": "I believe in bringing lightness and joy and enjoy conversations that flow naturally from light to deep. My approach is active listening, and I'm passionate about coffee, creative, playful. Whether you need someone to talk through challenges or explore new experiences, I'm here for genuine connection.",
            "micro_tags": ["coffee", "creative", "playful", "witty", "high-energy", "great-listener", "museums", "motivator"],
            "traits": {
                "energy": 8,
                "communication": 7,
                "activity": 8,
                "boundaries": 9,
                "safety": 9
            },
            "vibe": "Feeling creative and energetic today! Perfect for coffee chats and exploring new ideas.",
            "availability": "Available now",
            "video_url": None,
            "price_per_hour": 320,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        },
        {
            "id": str(uuid.uuid4()),
            "user_id": companions[1]["id"],  # Samir
            "bio_short": "Balanced thoughtful conversationalist who loves books, games and deep discussions.",
            "bio_long": "I believe in offering thoughtful guidance and enjoy deep, meaningful conversations. My approach is patient listening, and I'm passionate about books, games, intellectual. Whether you need someone to talk through challenges or explore new experiences, I'm here for genuine connection.",
            "micro_tags": ["books", "games", "intellectual", "warm", "calm", "great-listener", "theater", "problem-solver"],
            "traits": {
                "energy": 5,
                "communication": 9,
                "activity": 6,
                "boundaries": 8,
                "safety": 9
            },
            "vibe": "In the mood for meaningful conversations and maybe some strategic games!",
            "availability": "Available now",
            "video_url": None,
            "price_per_hour": 280,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        },
        {
            "id": str(uuid.uuid4()),
            "user_id": companions[2]["id"],  # Asha
            "bio_short": "Peaceful gentle soul who loves walks, nature and providing emotional support.",
            "bio_long": "I believe in being genuinely present with you and enjoy light-hearted chats. My approach is empathetic listening, and I'm passionate about walks, nature, fitness. Whether you need someone to talk through challenges or explore new experiences, I'm here for genuine connection.",
            "micro_tags": ["walks", "nature", "fitness", "gentle", "calm", "great-listener", "food_culture", "empathetic"],
            "traits": {
                "energy": 6,
                "communication": 8,
                "activity": 7,
                "boundaries": 9,
                "safety": 10
            },
            "vibe": "Perfect day for a peaceful walk and heart-to-heart conversation.",
            "availability": "Available later today",
            "video_url": None,
            "price_per_hour": 300,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        }
    ]
    
    await db.companions.insert_many(profiles)
    print(f"✅ Created {len(profiles)} companion profiles with rich micro_tags and traits")
    return profiles

async def create_onboarding_answers(companions):
    """Create sample onboarding answers for companions"""
    print("📝 Creating onboarding answers...")
    
    answers = [
        {
            "user_id": companions[0]["id"],  # Riya
            "answers": [
                {"question_id": "energy_level", "answer": 8},
                {"question_id": "communication_style", "answer": "playful"},
                {"question_id": "preferred_activities", "answer": ["coffee", "art", "music", "games"]},
                {"question_id": "social_comfort", "answer": 9},
                {"question_id": "listening_style", "answer": "active"},
                {"question_id": "boundary_setting", "answer": 9},
                {"question_id": "emotional_support", "answer": "distraction"},
                {"question_id": "conversation_depth", "answer": "mixed"},
                {"question_id": "humor_style", "answer": ["witty", "playful"]},
                {"question_id": "activity_level", "answer": 8}
            ],
            "created_at": datetime.now(timezone.utc)
        },
        {
            "user_id": companions[1]["id"],  # Samir
            "answers": [
                {"question_id": "energy_level", "answer": 5},
                {"question_id": "communication_style", "answer": "intellectual"},
                {"question_id": "preferred_activities", "answer": ["books", "games", "music"]},
                {"question_id": "social_comfort", "answer": 7},
                {"question_id": "listening_style", "answer": "patient"},
                {"question_id": "boundary_setting", "answer": 8},
                {"question_id": "emotional_support", "answer": "advice"},
                {"question_id": "conversation_depth", "answer": "deep"},
                {"question_id": "humor_style", "answer": ["warm", "storytelling"]},
                {"question_id": "activity_level", "answer": 6}
            ],
            "created_at": datetime.now(timezone.utc)
        },
        {
            "user_id": companions[2]["id"],  # Asha
            "answers": [
                {"question_id": "energy_level", "answer": 6},
                {"question_id": "communication_style", "answer": "gentle"},
                {"question_id": "preferred_activities", "answer": ["walks", "nature", "fitness", "food"]},
                {"question_id": "social_comfort", "answer": 8},
                {"question_id": "listening_style", "answer": "empathetic"},
                {"question_id": "boundary_setting", "answer": 9},
                {"question_id": "emotional_support", "answer": "presence"},
                {"question_id": "conversation_depth", "answer": "light"},
                {"question_id": "humor_style", "answer": ["warm"]},
                {"question_id": "activity_level", "answer": 7}
            ],
            "created_at": datetime.now(timezone.utc)
        }
    ]
    
    await db.onboard_answers.insert_many(answers)
    print(f"✅ Created onboarding answers for {len(answers)} companions")

async def create_customer_profiles(customers):
    """Create customer profiles with mood preferences"""
    print("🎯 Creating customer profiles...")
    
    profiles = [
        {
            "id": str(uuid.uuid4()),
            "user_id": customers[0]["id"],  # Priya
            "preferences": {
                "energy": 7,
                "communication": 8,
                "activity": 6
            },
            "created_at": datetime.now(timezone.utc)
        },
        {
            "id": str(uuid.uuid4()),
            "user_id": customers[1]["id"],  # Arjun
            "preferences": {
                "energy": 5,
                "communication": 9,
                "activity": 7
            },
            "created_at": datetime.now(timezone.utc)
        },
        {
            "id": str(uuid.uuid4()),
            "user_id": customers[2]["id"],  # Sneha
            "preferences": {
                "energy": 8,
                "communication": 7,
                "activity": 8
            },
            "created_at": datetime.now(timezone.utc)
        }
    ]
    
    await db.customer_profiles.insert_many(profiles)
    print(f"✅ Created {len(profiles)} customer profiles with mood preferences")

async def create_sample_bookings(customers, companions):
    """Create sample bookings in different states"""
    print("📅 Creating sample bookings...")
    
    # Create bookings with different statuses and times
    tomorrow = datetime.now(timezone.utc) + timedelta(days=1)
    day_after = datetime.now(timezone.utc) + timedelta(days=2)
    
    bookings = [
        {
            "id": str(uuid.uuid4()),
            "customer_id": customers[0]["id"],  # Priya -> Riya
            "companion_id": companions[0]["id"],
            "start_time": tomorrow.replace(hour=14, minute=0),  # 2 PM tomorrow
            "duration": 60,
            "activity": "coffee",
            "note": "Looking forward to a creative coffee chat!",
            "status": "requested",
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        },
        {
            "id": str(uuid.uuid4()),
            "customer_id": customers[1]["id"],  # Arjun -> Samir
            "companion_id": companions[1]["id"],
            "start_time": tomorrow.replace(hour=16, minute=30),  # 4:30 PM tomorrow
            "duration": 90,
            "activity": "conversation",
            "note": "Need someone to discuss some life decisions with.",
            "status": "accepted",
            "created_at": datetime.now(timezone.utc) - timedelta(hours=2),
            "updated_at": datetime.now(timezone.utc) - timedelta(hours=1)
        },
        {
            "id": str(uuid.uuid4()),
            "customer_id": customers[2]["id"],  # Sneha -> Asha
            "companion_id": companions[2]["id"],
            "start_time": day_after.replace(hour=10, minute=0),  # 10 AM day after
            "duration": 120,
            "activity": "walk",
            "note": "Would love to go for a nature walk and clear my head.",
            "status": "requested",
            "created_at": datetime.now(timezone.utc) - timedelta(minutes=30),
            "updated_at": datetime.now(timezone.utc) - timedelta(minutes=30)
        },
        {
            "id": str(uuid.uuid4()),
            "customer_id": customers[0]["id"],  # Priya -> Samir
            "companion_id": companions[1]["id"],
            "start_time": day_after.replace(hour=19, minute=0),  # 7 PM day after
            "duration": 60,
            "activity": "games",
            "note": "In the mood for some strategic games and intellectual conversation.",
            "status": "rejected",
            "created_at": datetime.now(timezone.utc) - timedelta(hours=5),
            "updated_at": datetime.now(timezone.utc) - timedelta(hours=4)
        }
    ]
    
    await db.bookings.insert_many(bookings)
    print(f"✅ Created {len(bookings)} sample bookings with different statuses")

async def main():
    """Main seeding function"""
    print("🚀 Starting CompanionMatch MVP seed data creation...")
    print("=" * 60)
    
    try:
        # Clear existing data
        await clear_all_data()
        
        # Create users
        customers, companions = await create_users()
        
        # Create companion profiles
        profiles = await create_companion_profiles(companions)
        
        # Create onboarding answers
        await create_onboarding_answers(companions)
        
        # Create customer profiles
        await create_customer_profiles(customers)
        
        # Create sample bookings
        await create_sample_bookings(customers, companions)
        
        print("=" * 60)
        print("🎉 CompanionMatch MVP seed data created successfully!")
        print()
        print("📋 TEST ACCOUNTS:")
        print()
        print("👥 CUSTOMERS (Find companions):")
        print("  📧 priya.customer@test.com")
        print("  📧 arjun.customer@test.com") 
        print("  📧 sneha.customer@test.com")
        print()
        print("🎭 COMPANIONS (Offer companionship):")
        print("  📧 riya.companion@test.com   - High-energy, creative, coffee lover")
        print("  📧 samir.companion@test.com  - Thoughtful, intellectual, book lover")
        print("  📧 asha.companion@test.com   - Gentle, nature lover, walks")
        print()
        print("🔑 PASSWORD FOR ALL: password123")
        print()
        print("📊 CREATED DATA:")
        print(f"  • {len(customers)} customers with profiles")
        print(f"  • {len(companions)} companions with full profiles")
        print(f"  • Rich micro_tags: coffee, creative, books, games, walks, nature, etc.")
        print(f"  • Personality traits with 5-dimension scoring")
        print(f"  • 4 sample bookings in different states (requested, accepted, rejected)")
        print()
        print("🧪 TESTING FLOWS:")
        print("  1. Register/Login as any role")
        print("  2. Companion onboarding (20 questions)")
        print("  3. Customer discovery with mood filtering")
        print("  4. Booking creation and management")
        print("  5. Companion request handling")
        print()
        print("✅ Ready for end-to-end testing!")
        
    except Exception as e:
        print(f"❌ Error during seeding: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        client.close()

if __name__ == "__main__":
    asyncio.run(main())