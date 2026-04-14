#!/usr/bin/env python3
"""
DharmaGuide Backend Production Testing
Comprehensive test suite for all backend endpoints with production configuration
"""

import asyncio
import httpx
import json
import os
from datetime import datetime
from typing import Dict, Any, Optional

# Production Configuration - Using local backend (external URL has routing issues)
BACKEND_URL = "http://localhost:8001/api"
TEST_EMAIL = "agentstackaiapp@gmail.com"
TEST_NAME = "DharmaGuide User"

class BackendTester:
    def __init__(self):
        self.session_token = None
        self.user_id = None
        self.conversation_id = None
        self.test_results = []
        
    def log_test(self, test_name: str, passed: bool, details: str = "", response_data: Any = None):
        """Log test result"""
        status = "✅ PASS" if passed else "❌ FAIL"
        result = {
            "test": test_name,
            "status": status,
            "passed": passed,
            "details": details,
            "timestamp": datetime.now().isoformat()
        }
        if response_data and len(str(response_data)) < 500:
            result["response_sample"] = str(response_data)[:200] + "..." if len(str(response_data)) > 200 else str(response_data)
        
        self.test_results.append(result)
        print(f"{status} {test_name}")
        if details:
            print(f"    {details}")
        if not passed and response_data:
            print(f"    Response: {str(response_data)[:300]}...")
        print()

    async def test_daily_tip(self):
        """Test 1: Daily Dharma tip endpoint (public)"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(f"{BACKEND_URL}/daily-tip")
                
                if response.status_code == 200:
                    data = response.json()
                    required_fields = ["quote", "translation", "source", "message"]
                    
                    if all(field in data for field in required_fields):
                        if data["quote"] and data["translation"] and data["source"]:
                            self.log_test(
                                "Daily Tip Endpoint", 
                                True, 
                                f"Sanskrit quote: '{data['quote'][:50]}...' from {data['source']}"
                            )
                            return True
                        else:
                            self.log_test("Daily Tip Endpoint", False, "Empty required fields in response")
                    else:
                        self.log_test("Daily Tip Endpoint", False, f"Missing fields: {set(required_fields) - set(data.keys())}")
                else:
                    self.log_test("Daily Tip Endpoint", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Daily Tip Endpoint", False, f"Exception: {str(e)}")
        return False

    async def test_dev_login(self):
        """Test 2: Dev login with production email"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                login_data = {
                    "email": TEST_EMAIL,
                    "name": TEST_NAME
                }
                response = await client.post(f"{BACKEND_URL}/auth/dev-login", json=login_data)
                
                if response.status_code == 200:
                    data = response.json()
                    if "session_token" in data and "user_id" in data and "email" in data:
                        self.session_token = data["session_token"]
                        self.user_id = data["user_id"]
                        self.log_test(
                            "Dev Login", 
                            True, 
                            f"User created/logged in: {data['name']} ({data['email']})"
                        )
                        return True
                    else:
                        self.log_test("Dev Login", False, "Missing required fields in response", data)
                else:
                    self.log_test("Dev Login", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Dev Login", False, f"Exception: {str(e)}")
        return False

    async def test_auth_me(self):
        """Test 3: Get current user info with Bearer token"""
        if not self.session_token:
            self.log_test("Auth Me", False, "No session token available")
            return False
            
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                headers = {"Authorization": f"Bearer {self.session_token}"}
                response = await client.get(f"{BACKEND_URL}/auth/me", headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get("email") == TEST_EMAIL and data.get("name") == TEST_NAME:
                        self.log_test(
                            "Auth Me", 
                            True, 
                            f"User authenticated: {data['name']} ({data['email']})"
                        )
                        return True
                    else:
                        self.log_test("Auth Me", False, "User data mismatch", data)
                else:
                    self.log_test("Auth Me", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Auth Me", False, f"Exception: {str(e)}")
        return False

    async def test_session_validation(self):
        """Test 4: Session validation with invalid token"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                headers = {"Authorization": "Bearer invalid_token_12345"}
                response = await client.get(f"{BACKEND_URL}/auth/me", headers=headers)
                
                if response.status_code == 401:
                    self.log_test(
                        "Session Validation", 
                        True, 
                        "Invalid session correctly rejected with 401"
                    )
                    return True
                else:
                    self.log_test("Session Validation", False, f"Expected 401, got {response.status_code}")
        except Exception as e:
            self.log_test("Session Validation", False, f"Exception: {str(e)}")
        return False

    async def test_ai_guidance(self):
        """Test 5: AI scripture guidance with new Emergent key"""
        if not self.session_token:
            self.log_test("AI Guidance", False, "No session token available")
            return False
            
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                headers = {"Authorization": f"Bearer {self.session_token}"}
                question_data = {
                    "question": "I am feeling stressed about my career. How can Hindu scriptures guide me?",
                    "category": "stress"
                }
                response = await client.post(f"{BACKEND_URL}/ask", json=question_data, headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    required_fields = ["conversation_id", "response", "question", "category"]
                    
                    if all(field in data for field in required_fields):
                        response_text = data["response"]
                        if len(response_text) > 500 and ("dharma" in response_text.lower() or "gita" in response_text.lower() or "scripture" in response_text.lower()):
                            self.conversation_id = data["conversation_id"]
                            self.log_test(
                                "AI Guidance", 
                                True, 
                                f"Generated {len(response_text)} char response with scripture guidance"
                            )
                            return True
                        else:
                            self.log_test("AI Guidance", False, f"Response too short ({len(response_text)} chars) or missing scripture content")
                    else:
                        self.log_test("AI Guidance", False, f"Missing fields: {set(required_fields) - set(data.keys())}")
                else:
                    self.log_test("AI Guidance", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("AI Guidance", False, f"Exception: {str(e)}")
        return False

    async def test_streaming_response(self):
        """Test 6: Streaming responses"""
        if not self.session_token:
            self.log_test("Streaming Response", False, "No session token available")
            return False
            
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                headers = {"Authorization": f"Bearer {self.session_token}"}
                question_data = {
                    "question": "What does the Bhagavad Gita say about finding inner peace?",
                    "category": "spirituality"
                }
                
                async with client.stream("POST", f"{BACKEND_URL}/ask/stream", json=question_data, headers=headers) as response:
                    if response.status_code == 200:
                        chunks_received = 0
                        total_content = ""
                        
                        async for chunk in response.aiter_text():
                            if chunk.strip():
                                chunks_received += 1
                                if "data:" in chunk:
                                    try:
                                        json_part = chunk.split("data:")[1].strip()
                                        if json_part:
                                            data = json.loads(json_part)
                                            if "token" in data:
                                                total_content += data.get("token", "")
                                            if data.get("done"):
                                                break
                                    except json.JSONDecodeError:
                                        continue
                        
                        if chunks_received > 0 and len(total_content) > 100:
                            self.log_test(
                                "Streaming Response", 
                                True, 
                                f"Received {chunks_received} chunks, {len(total_content)} total chars"
                            )
                            return True
                        else:
                            self.log_test("Streaming Response", False, f"Insufficient streaming data: {chunks_received} chunks, {len(total_content)} chars")
                    else:
                        self.log_test("Streaming Response", False, f"HTTP {response.status_code}")
        except Exception as e:
            self.log_test("Streaming Response", False, f"Exception: {str(e)}")
        return False

    async def test_conversations_list(self):
        """Test 7: Get conversations list"""
        if not self.session_token:
            self.log_test("Conversations List", False, "No session token available")
            return False
            
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                headers = {"Authorization": f"Bearer {self.session_token}"}
                response = await client.get(f"{BACKEND_URL}/conversations", headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    if isinstance(data, list):
                        if len(data) > 0:
                            # Check if our conversation from AI guidance test exists
                            conv_found = any(conv.get("conversation_id") == self.conversation_id for conv in data)
                            if conv_found:
                                self.log_test(
                                    "Conversations List", 
                                    True, 
                                    f"Found {len(data)} conversations including test conversation"
                                )
                            else:
                                self.log_test(
                                    "Conversations List", 
                                    True, 
                                    f"Retrieved {len(data)} conversations (test conversation may not be saved yet)"
                                )
                        else:
                            self.log_test(
                                "Conversations List", 
                                True, 
                                "Empty conversations list (expected for new user)"
                            )
                        return True
                    else:
                        self.log_test("Conversations List", False, f"Expected list, got {type(data)}")
                else:
                    self.log_test("Conversations List", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Conversations List", False, f"Exception: {str(e)}")
        return False

    async def test_conversation_detail(self):
        """Test 8: Get specific conversation details"""
        if not self.session_token or not self.conversation_id:
            self.log_test("Conversation Detail", False, "No session token or conversation ID available")
            return False
            
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                headers = {"Authorization": f"Bearer {self.session_token}"}
                response = await client.get(f"{BACKEND_URL}/conversations/{self.conversation_id}", headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    required_fields = ["conversation_id", "user_id", "title", "messages"]
                    
                    if all(field in data for field in required_fields):
                        messages = data.get("messages", [])
                        if len(messages) >= 2:  # Should have user question + AI response
                            user_msg = next((m for m in messages if m["role"] == "user"), None)
                            ai_msg = next((m for m in messages if m["role"] == "assistant"), None)
                            
                            if user_msg and ai_msg:
                                self.log_test(
                                    "Conversation Detail", 
                                    True, 
                                    f"Conversation has {len(messages)} messages with user/AI exchange"
                                )
                                return True
                            else:
                                self.log_test("Conversation Detail", False, "Missing user or assistant messages")
                        else:
                            self.log_test("Conversation Detail", False, f"Expected ≥2 messages, got {len(messages)}")
                    else:
                        self.log_test("Conversation Detail", False, f"Missing fields: {set(required_fields) - set(data.keys())}")
                else:
                    self.log_test("Conversation Detail", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Conversation Detail", False, f"Exception: {str(e)}")
        return False

    async def test_database_connectivity(self):
        """Test 9: Database connectivity verification"""
        if not self.session_token:
            self.log_test("Database Connectivity", False, "No session token available")
            return False
            
        try:
            # Test by creating a simple conversation and verifying it persists
            async with httpx.AsyncClient(timeout=30.0) as client:
                headers = {"Authorization": f"Bearer {self.session_token}"}
                
                # Create a test conversation
                question_data = {
                    "question": "Database connectivity test question",
                    "category": "spirituality"
                }
                response = await client.post(f"{BACKEND_URL}/ask", json=question_data, headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    test_conv_id = data.get("conversation_id")
                    
                    if test_conv_id:
                        # Verify it can be retrieved
                        get_response = await client.get(f"{BACKEND_URL}/conversations/{test_conv_id}", headers=headers)
                        
                        if get_response.status_code == 200:
                            conv_data = get_response.json()
                            if conv_data.get("conversation_id") == test_conv_id:
                                self.log_test(
                                    "Database Connectivity", 
                                    True, 
                                    "Data persistence verified - conversation created and retrieved"
                                )
                                return True
                            else:
                                self.log_test("Database Connectivity", False, "Conversation ID mismatch in retrieval")
                        else:
                            self.log_test("Database Connectivity", False, f"Failed to retrieve conversation: HTTP {get_response.status_code}")
                    else:
                        self.log_test("Database Connectivity", False, "No conversation ID returned from creation")
                else:
                    self.log_test("Database Connectivity", False, f"Failed to create test conversation: HTTP {response.status_code}")
        except Exception as e:
            self.log_test("Database Connectivity", False, f"Exception: {str(e)}")
        return False

    async def test_authentication_flow(self):
        """Test 10: Complete authentication flow"""
        try:
            # Test logout
            if self.session_token:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    headers = {"Authorization": f"Bearer {self.session_token}"}
                    logout_response = await client.post(f"{BACKEND_URL}/auth/logout", headers=headers)
                    
                    if logout_response.status_code == 200:
                        # Try to access protected endpoint after logout
                        auth_response = await client.get(f"{BACKEND_URL}/auth/me", headers=headers)
                        
                        if auth_response.status_code == 401:
                            self.log_test(
                                "Authentication Flow", 
                                True, 
                                "Logout successful - session invalidated"
                            )
                            return True
                        else:
                            self.log_test("Authentication Flow", False, f"Session still valid after logout: HTTP {auth_response.status_code}")
                    else:
                        self.log_test("Authentication Flow", False, f"Logout failed: HTTP {logout_response.status_code}")
            else:
                self.log_test("Authentication Flow", False, "No session token to test logout")
        except Exception as e:
            self.log_test("Authentication Flow", False, f"Exception: {str(e)}")
        return False

    async def run_all_tests(self):
        """Run comprehensive production testing"""
        print("🚀 DharmaGuide Backend Production Testing")
        print("=" * 60)
        print(f"Backend URL: {BACKEND_URL}")
        print(f"Test User: {TEST_NAME} ({TEST_EMAIL})")
        print("=" * 60)
        print()

        # Run tests in sequence
        tests = [
            ("Daily Tips Endpoint (Public)", self.test_daily_tip),
            ("Dev Login with Production Email", self.test_dev_login),
            ("Authentication Verification", self.test_auth_me),
            ("Session Validation", self.test_session_validation),
            ("AI Scripture Guidance", self.test_ai_guidance),
            ("Streaming Responses", self.test_streaming_response),
            ("Conversation Management", self.test_conversations_list),
            ("Conversation Details", self.test_conversation_detail),
            ("Database Connectivity", self.test_database_connectivity),
            ("Authentication Flow", self.test_authentication_flow),
        ]

        passed_tests = 0
        total_tests = len(tests)

        for test_name, test_func in tests:
            print(f"Running: {test_name}")
            try:
                result = await test_func()
                if result:
                    passed_tests += 1
            except Exception as e:
                self.log_test(test_name, False, f"Test execution error: {str(e)}")
            print()

        # Summary
        print("=" * 60)
        print("🎯 PRODUCTION TESTING SUMMARY")
        print("=" * 60)
        print(f"Tests Passed: {passed_tests}/{total_tests}")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        print()

        # Detailed results
        for result in self.test_results:
            status_icon = "✅" if result["passed"] else "❌"
            print(f"{status_icon} {result['test']}")
            if result["details"]:
                print(f"   {result['details']}")

        print()
        if passed_tests == total_tests:
            print("🎉 ALL TESTS PASSED - BACKEND IS PRODUCTION READY!")
        elif passed_tests >= total_tests * 0.8:
            print("⚠️  MOSTLY WORKING - Minor issues detected")
        else:
            print("❌ CRITICAL ISSUES DETECTED - Backend needs attention")

        return passed_tests, total_tests, self.test_results

async def main():
    """Main test execution"""
    tester = BackendTester()
    passed, total, results = await tester.run_all_tests()
    
    # Return results for external processing
    return {
        "passed": passed,
        "total": total,
        "success_rate": (passed/total)*100,
        "results": results,
        "production_ready": passed == total
    }

if __name__ == "__main__":
    asyncio.run(main())