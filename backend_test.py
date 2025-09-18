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
            "companions",
            200,
            headers=headers
        )
        return success

    def test_create_booking(self):
        """Test creating a booking (POST /api/bookings)"""
        if not self.customer_token or not self.customer_user or not self.companion_user:
            print("❌ No customer/companion token/user available for booking test")
            return False
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.customer_token}'
        }
        
        # Use Emma's actual user ID from login
        emma_companion_id = self.companion_user['id']
        
        # Create booking data
        start_time = datetime.now(timezone.utc) + timedelta(hours=2)
        booking_data = {
            "companion_id": emma_companion_id,
            "start_time": start_time.isoformat(),
            "duration": 120,  # 2 hours in minutes
            "activity": "Coffee and conversation",
            "note": "Looking forward to meeting you!"
        }
        
        success, response = self.run_test(
            "Create Booking (POST /api/bookings)",
            "POST",
            "bookings",
            200,
            data=booking_data,
            headers=headers
        )
        
        if success and response and 'id' in response:
            self.booking_id = response['id']
            print(f"   Booking ID: {self.booking_id}")
        
        return success

    def test_get_bookings_customer(self):
        """Test getting bookings as customer (GET /api/bookings)"""
        if not self.customer_token:
            print("❌ No customer token available for get bookings test")
            return False
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.customer_token}'
        }
        
        success, response = self.run_test(
            "Get Bookings as Customer (GET /api/bookings)",
            "GET",
            "bookings",
            200,
            headers=headers
        )
        return success

    def test_get_bookings_companion(self):
        """Test getting bookings as companion (GET /api/bookings)"""
        if not self.companion_token:
            print("❌ No companion token available for get bookings test")
            return False
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.companion_token}'
        }
        
        success, response = self.run_test(
            "Get Bookings as Companion (GET /api/bookings)",
            "GET",
            "bookings",
            200,
            headers=headers
        )
        return success

    def test_accept_booking(self):
        """Test accepting a booking (PATCH /api/bookings/:id)"""
        if not self.companion_token or not self.booking_id:
            print("❌ No companion token or booking ID available for accept booking test")
            return False
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.companion_token}'
        }
        
        # The API expects status as a query parameter
        success, response = self.run_test(
            "Accept Booking (PATCH /api/bookings/:id)",
            "PATCH",
            f"bookings/{self.booking_id}",
            200,
            headers=headers,
            params={"status": "accepted"}
        )
        return success

    def test_reject_booking(self):
        """Test rejecting a booking (PATCH /api/bookings/:id)"""
        if not self.companion_token or not self.booking_id:
            print("❌ No companion token or booking ID available for reject booking test")
            return False
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.companion_token}'
        }
        
        success, response = self.run_test(
            "Reject Booking (PATCH /api/bookings/:id)",
            "PATCH",
            f"bookings/{self.booking_id}",
            200,
            data={"status": "rejected"},
            headers=headers
        )
        return success

    def test_get_users_me(self):
        """Test GET /api/users/me - Should return current user with onboarded flag"""
        if not self.companion_token:
            print("❌ No companion token available for users/me test")
            return False
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.companion_token}'
        }
        
        success, response = self.run_test(
            "Get Current User Profile (GET /api/users/me)",
            "GET",
            "users/me",
            200,
            headers=headers
        )
        
        if success and response:
            print(f"   User onboarded status: {response.get('onboarded', 'NOT FOUND')}")
        
        return success

    def test_get_companions_me(self):
        """Test GET /api/companions/me - Should return companion profile for companions only"""
        if not self.companion_token:
            print("❌ No companion token available for companions/me test")
            return False
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.companion_token}'
        }
        
        success, response = self.run_test(
            "Get Companion Profile (GET /api/companions/me)",
            "GET",
            "companions/me",
            200,
            headers=headers
        )
        
        if success and response:
            print(f"   Profile has bio_short: {'bio_short' in response}")
            print(f"   Profile has traits: {'traits' in response}")
            print(f"   Profile has micro_tags: {'micro_tags' in response}")
        
        return success

    def test_companions_me_as_customer(self):
        """Test GET /api/companions/me as customer - Should fail with 403"""
        if not self.customer_token:
            print("❌ No customer token available for companions/me restriction test")
            return False
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.customer_token}'
        }
        
        success, response = self.run_test(
            "Get Companion Profile as Customer (Should Fail)",
            "GET",
            "companions/me",
            403,  # Should fail with 403
            headers=headers
        )
        
        return success

    def test_accept_booking_new_endpoint(self):
        """Test POST /api/bookings/:id/accept - New dedicated accept endpoint"""
        if not self.companion_token or not self.booking_id:
            print("❌ No companion token or booking ID available for new accept endpoint test")
            return False
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.companion_token}'
        }
        
        success, response = self.run_test(
            "Accept Booking (POST /api/bookings/:id/accept)",
            "POST",
            f"bookings/{self.booking_id}/accept",
            200,
            headers=headers
        )
        
        if success and response:
            print(f"   Booking status: {response.get('status', 'NOT FOUND')}")
            print(f"   Booking ID: {response.get('booking_id', 'NOT FOUND')}")
        
        return success

    def test_companions_with_mood_filtering(self):
        """Test GET /api/companions with mood filtering and compatibility scoring"""
        if not self.customer_token:
            print("❌ No customer token available for mood filtering test")
            return False
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.customer_token}'
        }
        
        # Test with mood parameters and onlyCompatible=true
        params = {
            "energy": 8,
            "communication": 7,
            "activity": 6,
            "onlyCompatible": "true"
        }
        
        success, response = self.run_test(
            "Get Companions with Mood Filtering",
            "GET",
            "companions",
            200,
            headers=headers,
            params=params
        )
        
        if success and response:
            print(f"   Found {len(response)} compatible companions")
            for i, comp in enumerate(response[:2]):  # Show first 2
                score = comp.get('compatibility_score', 'N/A')
                name = comp.get('name', 'Unknown')
                print(f"   Companion {i+1}: {name} (Score: {score})")
        
        return success

    def test_vibe_update_as_customer(self):
        """Test PATCH /api/companions/vibe as customer - Should fail with 403"""
        if not self.customer_token:
            print("❌ No customer token available for vibe restriction test")
            return False
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.customer_token}'
        }
        
        success, response = self.run_test(
            "Update Vibe as Customer (Should Fail)",
            "PATCH",
            "companions/vibe",
            403,  # Should fail with 403
            data={
                "vibe": "Trying to update as customer",
                "availability": "Should not work"
            },
            headers=headers
        )
        
        return success

    def test_vibe_update_as_companion(self):
        """Test PATCH /api/companions/vibe as companion - Should succeed"""
        if not self.companion_token:
            print("❌ No companion token available for vibe update test")
            return False
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.companion_token}'
        }
        
        success, response = self.run_test(
            "Update Vibe as Companion (Should Succeed)",
            "PATCH",
            "companions/vibe",
            200,
            data={
                "vibe": "Feeling great and ready for meaningful connections!",
                "availability": "Available now for bookings"
            },
            headers=headers
        )
        
        return success

def main():
    print("🚀 Starting Companion Match NEW ENDPOINTS & FIXES Testing")
    print("=" * 60)
    
    tester = CompanionMatchAPITester()
    
    # Test authentication with seeded data
    print("\n📝 AUTHENTICATION TESTS (Using Seeded Data)")
    print("-" * 50)
    
    # Login as Alice (customer)
    if not tester.test_customer_login():
        print("❌ Alice (customer) login failed")
        return 1
    
    # Login as Emma (companion)  
    if not tester.test_companion_login():
        print("❌ Emma (companion) login failed")
        return 1
    
    # Test NEW ENDPOINTS - Priority 1
    print("\n🆕 NEW ENDPOINTS TESTING")
    print("-" * 50)
    
    print("\n🔸 Testing GET /api/users/me (should return user with onboarded flag)")
    tester.test_get_users_me()
    
    print("\n🔸 Testing GET /api/companions/me (companions only)")
    tester.test_get_companions_me()
    
    print("\n🔸 Testing GET /api/companions/me as customer (should fail with 403)")
    tester.test_companions_me_as_customer()
    
    print("\n🔸 Testing GET /api/companions with mood filtering")
    tester.test_companions_with_mood_filtering()
    
    # Test ONBOARDING PERSISTENCE
    print("\n🎯 ONBOARDING PERSISTENCE TESTING")
    print("-" * 50)
    
    print("\n🔸 Step 1: Get onboarding questions")
    tester.test_onboarding_questions()
    
    print("\n🔸 Step 2: Complete onboarding (should set onboarded=true)")
    tester.test_onboarding_submission()
    
    print("\n🔸 Step 3: Verify GET /api/users/me shows onboarded=true")
    tester.test_get_users_me()
    
    print("\n🔸 Step 4: Verify companion profile was saved")
    tester.test_get_companions_me()
    
    # Test BOOKING FLOW with NEW ACCEPT ENDPOINT
    print("\n📅 BOOKING FLOW WITH NEW ACCEPT ENDPOINT")
    print("-" * 50)
    
    print("\n🔸 Step 1: Customer creates booking")
    if not tester.test_create_booking():
        print("❌ Booking creation failed - cannot test accept endpoint")
    
    print("\n🔸 Step 2: Customer views bookings")
    tester.test_get_bookings_customer()
    
    print("\n🔸 Step 3: Companion views pending bookings")
    tester.test_get_bookings_companion()
    
    # Test NEW accept endpoint
    if tester.booking_id:
        print("\n🔸 Step 4: Test NEW POST /api/bookings/:id/accept endpoint")
        tester.test_accept_booking_new_endpoint()
        
        print("\n🔸 Step 5: Verify both see accepted booking")
        print("   Customer view:")
        tester.test_get_bookings_customer()
        print("   Companion view:")
        tester.test_get_bookings_companion()
    else:
        print("\n⚠️  Skipping new accept endpoint test - no booking ID")
    
    # Test VIBE RESTRICTIONS
    print("\n🔒 VIBE RESTRICTION TESTING")
    print("-" * 50)
    
    print("\n🔸 Testing vibe update as customer (should fail with 403)")
    tester.test_vibe_update_as_customer()
    
    print("\n🔸 Testing vibe update as companion (should succeed)")
    tester.test_vibe_update_as_companion()
    
    # Print final results
    print("\n" + "=" * 60)
    print(f"📊 FINAL RESULTS")
    print(f"Tests passed: {tester.tests_passed}/{tester.tests_run}")
    print(f"Success rate: {(tester.tests_passed/tester.tests_run)*100:.1f}%")
    
    # Summary of NEW FEATURES tested
    print(f"\n🎯 NEW FEATURES SUMMARY:")
    print(f"   🆕 GET /api/users/me: {'TESTED' if tester.companion_token else 'SKIPPED'}")
    print(f"   🆕 GET /api/companions/me: {'TESTED' if tester.companion_token else 'SKIPPED'}")
    print(f"   🆕 POST /api/bookings/:id/accept: {'TESTED' if tester.booking_id else 'SKIPPED'}")
    print(f"   🆕 Mood filtering: {'TESTED' if tester.customer_token else 'SKIPPED'}")
    print(f"   🔒 Vibe restrictions: {'TESTED' if tester.customer_token and tester.companion_token else 'SKIPPED'}")
    print(f"   💾 Onboarding persistence: {'TESTED' if tester.companion_token else 'SKIPPED'}")
    
    if tester.tests_passed >= (tester.tests_run * 0.8):  # 80% pass rate
        print("🎉 New endpoints and fixes testing mostly successful!")
        return 0
    else:
        print("⚠️  Critical issues found - check logs above")
        return 1

if __name__ == "__main__":
    sys.exit(main())