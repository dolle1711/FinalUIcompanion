import requests
import sys
import json
from datetime import datetime, timezone, timedelta

class CompanionMatchAPITester:
    def __init__(self, base_url="https://vibe-finder-4.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.customer_token = None
        self.companion_token = None
        self.tests_run = 0
        self.tests_passed = 0
        self.customer_user = None
        self.companion_user = None
        self.booking_id = None

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None, params=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        if headers is None:
            headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, params=params)
            elif method == 'PATCH':
                response = requests.patch(url, json=data, headers=headers, params=params)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2)[:300]}...")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Error: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_customer_registration(self):
        """Test customer registration"""
        test_email = f"test_customer_{datetime.now().strftime('%H%M%S')}@example.com"
        success, response = self.run_test(
            "Customer Registration",
            "POST",
            "auth/register",
            200,
            data={
                "email": test_email,
                "password": "TestPass123!",
                "full_name": "Test Customer",
                "role": "customer"
            }
        )
        if success and 'access_token' in response:
            self.customer_token = response['access_token']
            self.customer_user = response['user']
            return True
        return False

    def test_companion_registration(self):
        """Test companion registration"""
        test_email = f"test_companion_{datetime.now().strftime('%H%M%S')}@example.com"
        success, response = self.run_test(
            "Companion Registration",
            "POST",
            "auth/register",
            200,
            data={
                "email": test_email,
                "password": "TestPass123!",
                "full_name": "Test Companion",
                "role": "companion"
            }
        )
        if success and 'access_token' in response:
            self.companion_token = response['access_token']
            self.companion_user = response['user']
            return True
        return False

    def test_customer_login(self):
        """Test customer login with seed data"""
        success, response = self.run_test(
            "Customer Login (Seed Data)",
            "POST",
            "auth/login",
            200,
            data={
                "email": "alice@example.com",
                "password": "password123"
            }
        )
        if success and 'access_token' in response:
            self.customer_token = response['access_token']
            self.customer_user = response['user']
            return True
        return False

    def test_companion_login(self):
        """Test companion login with seed data"""
        success, response = self.run_test(
            "Companion Login (Seed Data)",
            "POST",
            "auth/login",
            200,
            data={
                "email": "emma@example.com",
                "password": "password123"
            }
        )
        if success and 'access_token' in response:
            self.companion_token = response['access_token']
            self.companion_user = response['user']
            return True
        return False

    def test_onboarding_questions(self):
        """Test fetching onboarding questions"""
        if not self.companion_token:
            print("❌ No companion token available for onboarding test")
            return False
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.companion_token}'
        }
        
        success, response = self.run_test(
            "Get Onboarding Questions",
            "GET",
            "onboarding/questions",
            200,
            headers=headers
        )
        return success

    def test_onboarding_submission(self):
        """Test companion onboarding submission"""
        if not self.companion_token or not self.companion_user:
            print("❌ No companion token/user available for onboarding submission")
            return False
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.companion_token}'
        }
        
        # Comprehensive onboarding answers matching the 20-question format
        answers = [
            {"question_id": "energy_level", "answer": 8},
            {"question_id": "communication_style", "answer": "playful"},
            {"question_id": "preferred_activities", "answer": ["coffee", "walks", "games"]},
            {"question_id": "social_comfort", "answer": 7},
            {"question_id": "listening_style", "answer": "active"},
            {"question_id": "boundary_setting", "answer": 9},
            {"question_id": "emotional_support", "answer": "presence"},
            {"question_id": "conversation_depth", "answer": "mixed"},
            {"question_id": "conflict_handling", "answer": "diplomatic"},
            {"question_id": "humor_style", "answer": ["witty", "warm"]},
            {"question_id": "activity_level", "answer": 6},
            {"question_id": "time_preference", "answer": ["afternoon", "evening"]},
            {"question_id": "personal_space", "answer": 5},
            {"question_id": "adventure_level", "answer": 7},
            {"question_id": "support_style", "answer": "listen"},
            {"question_id": "cultural_interests", "answer": ["museums", "food_culture"]},
            {"question_id": "stress_response", "answer": "calm"},
            {"question_id": "learning_style", "answer": "discussion"},
            {"question_id": "social_battery", "answer": "medium"},
            {"question_id": "companion_goals", "answer": ["friendship", "support", "fun"]}
        ]
        
        success, response = self.run_test(
            "Submit Companion Onboarding",
            "POST",
            "companions/onboard",
            200,
            data={
                "user_id": self.companion_user['id'],
                "answers": answers
            },
            headers=headers
        )
        return success

    def test_companion_profiles(self):
        """Test fetching companion profiles"""
        if not self.customer_token:
            print("❌ No customer token available for profiles test")
            return False
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.customer_token}'
        }
        
        success, response = self.run_test(
            "Get Companion Profiles",
            "GET",
            "companions/profiles",
            200,
            headers=headers
        )
        return success

    def test_find_matches(self):
        """Test matching algorithm"""
        if not self.customer_token:
            print("❌ No customer token available for matching test")
            return False
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.customer_token}'
        }
        
        mood_data = {
            "energy_preference": 7,
            "communication_preference": 8,
            "activity_preference": 6
        }
        
        success, response = self.run_test(
            "Find Matches",
            "POST",
            "matching/find-matches",
            200,
            data=mood_data,
            headers=headers
        )
        return success

    def test_booking_request(self):
        """Test creating a booking request"""
        if not self.customer_token or not self.customer_user or not self.companion_user:
            print("❌ No customer/companion token/user available for booking test")
            return False
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.customer_token}'
        }
        
        # Use the actual companion ID from our test companion
        booking_data = {
            "customer_id": self.customer_user['id'],
            "companion_id": self.companion_user['id'],
            "mood_context": {
                "energy_preference": 7,
                "communication_preference": 8,
                "activity_preference": 6
            },
            "message": "Hi! I'd love to connect with you."
        }
        
        success, response = self.run_test(
            "Create Booking Request",
            "POST",
            "bookings/request",
            200,
            data=booking_data,
            headers=headers
        )
        return success

    def test_pending_bookings(self):
        """Test fetching pending bookings"""
        if not self.companion_token:
            print("❌ No companion token available for pending bookings test")
            return False
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.companion_token}'
        }
        
        success, response = self.run_test(
            "Get Pending Bookings",
            "GET",
            "bookings/pending",
            200,
            headers=headers
        )
        return success

    def test_explain_match(self):
        """Test match explanation endpoint"""
        if not self.customer_token or not self.companion_user:
            print("❌ No customer token or companion user available for explain match test")
            return False
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.customer_token}'
        }
        
        params = {
            "companion_id": self.companion_user['id'],
            "energy_pref": 7,
            "comm_pref": 8,
            "activity_pref": 6
        }
        
        success, response = self.run_test(
            "Explain Match",
            "GET",
            "explain-match",
            200,
            headers=headers,
            params=params
        )
        return success

def main():
    print("🚀 Starting Companion Match API Tests")
    print("=" * 50)
    
    tester = CompanionMatchAPITester()
    
    # Test authentication first
    print("\n📝 AUTHENTICATION TESTS")
    print("-" * 30)
    
    # Try with seed data first
    if not tester.test_customer_login():
        print("❌ Seed customer login failed, trying registration")
        if not tester.test_customer_registration():
            print("❌ Customer authentication completely failed")
            return 1
    
    if not tester.test_companion_login():
        print("❌ Seed companion login failed, trying registration")
        if not tester.test_companion_registration():
            print("❌ Companion authentication completely failed")
            return 1
    
    # Test onboarding flow
    print("\n🎯 ONBOARDING TESTS")
    print("-" * 30)
    tester.test_onboarding_questions()
    tester.test_onboarding_submission()
    
    # Test matching system
    print("\n💕 MATCHING TESTS")
    print("-" * 30)
    tester.test_companion_profiles()
    tester.test_find_matches()
    tester.test_explain_match()
    
    # Test booking system
    print("\n📅 BOOKING TESTS")
    print("-" * 30)
    tester.test_booking_request()
    tester.test_pending_bookings()
    
    # Print final results
    print("\n" + "=" * 50)
    print(f"📊 FINAL RESULTS")
    print(f"Tests passed: {tester.tests_passed}/{tester.tests_run}")
    print(f"Success rate: {(tester.tests_passed/tester.tests_run)*100:.1f}%")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print("⚠️  Some tests failed - check logs above")
        return 1

if __name__ == "__main__":
    sys.exit(main())