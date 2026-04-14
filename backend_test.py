#!/usr/bin/env python3
"""
DharmaGuide Backend API Testing Suite
Tests all backend endpoints after LLM integration fix with emergentintegrations library.
"""

import asyncio
import httpx
import json
from datetime import datetime
import sys

# Backend URL - using local backend since external URL is not accessible
BACKEND_URL = "http://localhost:8001/api"

class DharmaGuideAPITester:
    def __init__(self):
        self.session_token = None
        self.user_data = None
        self.conversation_id = None
        self.test_results = []
        
    def log_test(self, test_name, status, details=""):
        """Log test result"""
        result = {
            "test": test_name,
            "status": status,
            "details": details,
            "timestamp": datetime.now().isoformat()
        }
        self.test_results.append(result)
        status_icon = "✅" if status == "PASS" else "❌" if status == "FAIL" else "⚠️"
        print(f"{status_icon} {test_name}: {status}")
        if details:
            print(f"   Details: {details}")
    
    async def test_dev_login(self):
        """Test POST /api/auth/dev-login"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{BACKEND_URL}/auth/dev-login",
                    json={
                        "name": "Spiritual Seeker",
                        "email": "seeker@dharma.com"
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if "session_token" in data and "user_id" in data:
                        self.session_token = data["session_token"]
                        self.user_data = data
                        self.log_test("Dev Login", "PASS", f"User: {data.get('name')} ({data.get('email')})")
                        return True
                    else:
                        self.log_test("Dev Login", "FAIL", "Missing session_token or user_id in response")
                        return False
                else:
                    self.log_test("Dev Login", "FAIL", f"HTTP {response.status_code}: {response.text}")
                    return False
                    
        except Exception as e:
            self.log_test("Dev Login", "FAIL", f"Exception: {str(e)}")
            return False
    
    async def test_auth_me(self):
        """Test GET /api/auth/me with Bearer token"""
        if not self.session_token:
            self.log_test("Auth Me", "SKIP", "No session token available")
            return False
            
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    f"{BACKEND_URL}/auth/me",
                    headers={"Authorization": f"Bearer {self.session_token}"}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if "user_id" in data and "email" in data:
                        self.log_test("Auth Me", "PASS", f"Retrieved user: {data.get('name')}")
                        return True
                    else:
                        self.log_test("Auth Me", "FAIL", "Missing user data in response")
                        return False
                else:
                    self.log_test("Auth Me", "FAIL", f"HTTP {response.status_code}: {response.text}")
                    return False
                    
        except Exception as e:
            self.log_test("Auth Me", "FAIL", f"Exception: {str(e)}")
            return False
    
    async def test_daily_tip(self):
        """Test GET /api/daily-tip"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(f"{BACKEND_URL}/daily-tip")
                
                if response.status_code == 200:
                    data = response.json()
                    required_fields = ["quote", "translation", "source", "message"]
                    if all(field in data for field in required_fields):
                        self.log_test("Daily Tip", "PASS", f"Sanskrit: {data['quote'][:30]}... Source: {data['source']}")
                        return True
                    else:
                        missing = [f for f in required_fields if f not in data]
                        self.log_test("Daily Tip", "FAIL", f"Missing fields: {missing}")
                        return False
                else:
                    self.log_test("Daily Tip", "FAIL", f"HTTP {response.status_code}: {response.text}")
                    return False
                    
        except Exception as e:
            self.log_test("Daily Tip", "FAIL", f"Exception: {str(e)}")
            return False
    
    async def test_ask_question(self):
        """Test POST /api/ask - CRITICAL LLM integration test"""
        if not self.session_token:
            self.log_test("Ask Question (LLM)", "SKIP", "No session token available")
            return False
            
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:  # Longer timeout for LLM
                response = await client.post(
                    f"{BACKEND_URL}/ask",
                    headers={"Authorization": f"Bearer {self.session_token}"},
                    json={
                        "question": "I am feeling stressed about my career. What does the Bhagavad Gita say about finding purpose in work?",
                        "category": "stress"
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    required_fields = ["conversation_id", "response", "question"]
                    if all(field in data for field in required_fields):
                        self.conversation_id = data["conversation_id"]
                        response_text = data["response"]
                        
                        # Check if response is substantial (not just error message)
                        if len(response_text) > 100:
                            # Check for scripture references (key indicator of working LLM)
                            has_scripture = any(keyword in response_text.lower() for keyword in 
                                              ["bhagavad", "gita", "sanskrit", "shloka", "verse", "chapter"])
                            
                            if has_scripture:
                                self.log_test("Ask Question (LLM)", "PASS", 
                                            f"Generated {len(response_text)} chars with scripture references")
                                return True
                            else:
                                self.log_test("Ask Question (LLM)", "WARN", 
                                            f"Response generated but lacks scripture references: {response_text[:100]}...")
                                return False
                        else:
                            self.log_test("Ask Question (LLM)", "FAIL", 
                                        f"Response too short, likely error: {response_text}")
                            return False
                    else:
                        missing = [f for f in required_fields if f not in data]
                        self.log_test("Ask Question (LLM)", "FAIL", f"Missing fields: {missing}")
                        return False
                else:
                    self.log_test("Ask Question (LLM)", "FAIL", f"HTTP {response.status_code}: {response.text}")
                    return False
                    
        except Exception as e:
            self.log_test("Ask Question (LLM)", "FAIL", f"Exception: {str(e)}")
            return False
    
    async def test_ask_stream(self):
        """Test POST /api/ask/stream - Streaming LLM responses"""
        if not self.session_token:
            self.log_test("Ask Stream", "SKIP", "No session token available")
            return False
            
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                async with client.stream(
                    "POST",
                    f"{BACKEND_URL}/ask/stream",
                    headers={"Authorization": f"Bearer {self.session_token}"},
                    json={
                        "question": "What is dharma in simple terms?",
                        "category": "spirituality"
                    }
                ) as response:
                    
                    if response.status_code == 200:
                        tokens_received = 0
                        done_received = False
                        
                        async for line in response.aiter_lines():
                            if line.startswith("data: "):
                                try:
                                    data = json.loads(line[6:])  # Remove "data: " prefix
                                    if data.get("token"):
                                        tokens_received += 1
                                    if data.get("done"):
                                        done_received = True
                                        break
                                except json.JSONDecodeError:
                                    continue
                        
                        if tokens_received > 0 and done_received:
                            self.log_test("Ask Stream", "PASS", f"Received {tokens_received} tokens, stream completed")
                            return True
                        else:
                            self.log_test("Ask Stream", "FAIL", f"Tokens: {tokens_received}, Done: {done_received}")
                            return False
                    else:
                        self.log_test("Ask Stream", "FAIL", f"HTTP {response.status_code}")
                        return False
                        
        except Exception as e:
            self.log_test("Ask Stream", "FAIL", f"Exception: {str(e)}")
            return False
    
    async def test_conversations_list(self):
        """Test GET /api/conversations"""
        if not self.session_token:
            self.log_test("Conversations List", "SKIP", "No session token available")
            return False
            
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    f"{BACKEND_URL}/conversations",
                    headers={"Authorization": f"Bearer {self.session_token}"}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if isinstance(data, list):
                        if len(data) > 0:
                            # Check if conversation from ask test exists
                            conv_found = any(conv.get("conversation_id") == self.conversation_id for conv in data)
                            if conv_found:
                                self.log_test("Conversations List", "PASS", f"Found {len(data)} conversations including test conversation")
                            else:
                                self.log_test("Conversations List", "PASS", f"Found {len(data)} conversations (test conversation not found)")
                        else:
                            self.log_test("Conversations List", "PASS", "Empty conversation list (expected for new user)")
                        return True
                    else:
                        self.log_test("Conversations List", "FAIL", f"Expected list, got: {type(data)}")
                        return False
                else:
                    self.log_test("Conversations List", "FAIL", f"HTTP {response.status_code}: {response.text}")
                    return False
                    
        except Exception as e:
            self.log_test("Conversations List", "FAIL", f"Exception: {str(e)}")
            return False
    
    async def test_conversation_detail(self):
        """Test GET /api/conversations/{id}"""
        if not self.session_token or not self.conversation_id:
            self.log_test("Conversation Detail", "SKIP", "No session token or conversation ID available")
            return False
            
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    f"{BACKEND_URL}/conversations/{self.conversation_id}",
                    headers={"Authorization": f"Bearer {self.session_token}"}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    required_fields = ["conversation_id", "messages", "title"]
                    if all(field in data for field in required_fields):
                        messages = data["messages"]
                        if len(messages) >= 2:  # Should have user + assistant messages
                            self.log_test("Conversation Detail", "PASS", 
                                        f"Retrieved conversation with {len(messages)} messages")
                            return True
                        else:
                            self.log_test("Conversation Detail", "FAIL", 
                                        f"Expected at least 2 messages, got {len(messages)}")
                            return False
                    else:
                        missing = [f for f in required_fields if f not in data]
                        self.log_test("Conversation Detail", "FAIL", f"Missing fields: {missing}")
                        return False
                else:
                    self.log_test("Conversation Detail", "FAIL", f"HTTP {response.status_code}: {response.text}")
                    return False
                    
        except Exception as e:
            self.log_test("Conversation Detail", "FAIL", f"Exception: {str(e)}")
            return False
    
    async def run_all_tests(self):
        """Run all backend API tests"""
        print("🚀 Starting DharmaGuide Backend API Testing Suite")
        print(f"Backend URL: {BACKEND_URL}")
        print("=" * 60)
        
        # Test sequence - order matters for dependencies
        tests = [
            ("Daily Tip (Public)", self.test_daily_tip),
            ("Dev Login", self.test_dev_login),
            ("Auth Me", self.test_auth_me),
            ("Ask Question (LLM Integration)", self.test_ask_question),
            ("Ask Stream", self.test_ask_stream),
            ("Conversations List", self.test_conversations_list),
            ("Conversation Detail", self.test_conversation_detail),
        ]
        
        passed = 0
        failed = 0
        skipped = 0
        
        for test_name, test_func in tests:
            print(f"\n🧪 Running: {test_name}")
            result = await test_func()
            if result is True:
                passed += 1
            elif result is False:
                failed += 1
            else:
                skipped += 1
        
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print(f"✅ Passed: {passed}")
        print(f"❌ Failed: {failed}")
        print(f"⚠️ Skipped: {skipped}")
        print(f"📈 Total: {passed + failed + skipped}")
        
        if failed > 0:
            print("\n❌ FAILED TESTS:")
            for result in self.test_results:
                if result["status"] == "FAIL":
                    print(f"  • {result['test']}: {result['details']}")
        
        return failed == 0

async def main():
    """Main test runner"""
    tester = DharmaGuideAPITester()
    success = await tester.run_all_tests()
    
    if success:
        print("\n🎉 All tests passed! Backend is working correctly.")
        sys.exit(0)
    else:
        print("\n💥 Some tests failed. Check the details above.")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())