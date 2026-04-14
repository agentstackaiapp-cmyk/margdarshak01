#!/usr/bin/env python3
"""
LLM Integration Test for DharmaGuide
Testing the Emergent LLM API fix with new endpoint: https://api.emergent.sh/v1
"""

import asyncio
import httpx
import json
import os
from datetime import datetime
from typing import Dict, Any, Optional

# Backend URL for testing
BACKEND_URL = "http://localhost:8001"
API_BASE = f"{BACKEND_URL}/api"

class LLMIntegrationTester:
    def __init__(self):
        self.session_token = None
        self.test_results = []
        
    def log_result(self, test_name: str, passed: bool, details: str = ""):
        """Log test result"""
        result = {
            "test": test_name,
            "passed": passed,
            "details": details,
            "timestamp": datetime.now().isoformat()
        }
        self.test_results.append(result)
        status = "✅" if passed else "❌"
        print(f"{status} {test_name}")
        if details:
            print(f"   {details}")
    
    async def test_dev_login(self):
        """Test dev login to get authentication token"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{API_BASE}/auth/dev-login",
                    json={
                        "name": "Test User",
                        "email": "test@example.com"
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if "session_token" in data:
                        self.session_token = data["session_token"]
                        self.log_result(
                            "Dev Login Authentication", 
                            True, 
                            f"Successfully authenticated user: {data.get('name', 'Unknown')}"
                        )
                        return True
                    else:
                        self.log_result(
                            "Dev Login Authentication", 
                            False, 
                            "No session_token in response"
                        )
                        return False
                else:
                    self.log_result(
                        "Dev Login Authentication", 
                        False, 
                        f"HTTP {response.status_code}: {response.text}"
                    )
                    return False
                    
        except Exception as e:
            self.log_result(
                "Dev Login Authentication", 
                False, 
                f"Connection error: {str(e)}"
            )
            return False
    
    async def test_ai_guidance_api(self):
        """Test POST /api/ask with spiritual question to verify LLM integration"""
        if not self.session_token:
            self.log_result(
                "AI Guidance API Test", 
                False, 
                "No authentication token available"
            )
            return False
            
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                # Test with a spiritual question
                spiritual_question = "I am feeling stressed and anxious about my future. What guidance do the Hindu scriptures offer for finding peace?"
                
                response = await client.post(
                    f"{API_BASE}/ask",
                    headers={"Authorization": f"Bearer {self.session_token}"},
                    json={
                        "question": spiritual_question,
                        "category": "stress"
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Check response structure
                    required_fields = ["conversation_id", "title", "question", "response", "category"]
                    missing_fields = [field for field in required_fields if field not in data]
                    
                    if missing_fields:
                        self.log_result(
                            "AI Guidance API Response Structure", 
                            False, 
                            f"Missing fields: {missing_fields}"
                        )
                        return False
                    
                    # Check if we got a meaningful response
                    ai_response = data.get("response", "")
                    if len(ai_response) > 100:  # Should be a substantial response
                        self.log_result(
                            "AI Guidance API - LLM Integration", 
                            True, 
                            f"Generated {len(ai_response)} character response with conversation_id: {data.get('conversation_id')}"
                        )
                        
                        # Check if response contains scripture references (basic check)
                        if any(keyword in ai_response.lower() for keyword in ["gita", "scripture", "dharma", "sanskrit"]):
                            self.log_result(
                                "AI Guidance API - Scripture Content", 
                                True, 
                                "Response contains scripture-based content"
                            )
                        else:
                            self.log_result(
                                "AI Guidance API - Scripture Content", 
                                False, 
                                "Response may not contain scripture references"
                            )
                        
                        return True
                    else:
                        self.log_result(
                            "AI Guidance API - Response Quality", 
                            False, 
                            f"Response too short ({len(ai_response)} chars): {ai_response[:100]}..."
                        )
                        return False
                        
                elif response.status_code == 500:
                    # Check for specific LLM integration errors
                    try:
                        error_data = response.json()
                        error_detail = error_data.get("detail", "")
                        
                        if "Route not found" in error_detail or "404" in error_detail:
                            self.log_result(
                                "AI Guidance API - LLM Integration", 
                                False, 
                                "LLM API endpoint still returning 404 - integration not fixed"
                            )
                        elif "litellm" in error_detail.lower():
                            self.log_result(
                                "AI Guidance API - LLM Integration", 
                                False, 
                                f"LLM integration error: {error_detail}"
                            )
                        else:
                            self.log_result(
                                "AI Guidance API - LLM Integration", 
                                False, 
                                f"Server error: {error_detail}"
                            )
                    except:
                        self.log_result(
                            "AI Guidance API - LLM Integration", 
                            False, 
                            f"HTTP 500 error: {response.text[:200]}"
                        )
                    return False
                else:
                    self.log_result(
                        "AI Guidance API Test", 
                        False, 
                        f"HTTP {response.status_code}: {response.text[:200]}"
                    )
                    return False
                    
        except Exception as e:
            self.log_result(
                "AI Guidance API Test", 
                False, 
                f"Connection error: {str(e)}"
            )
            return False
    
    async def test_streaming_ai_api(self):
        """Test POST /api/ask/stream for streaming responses"""
        if not self.session_token:
            self.log_result(
                "Streaming AI API Test", 
                False, 
                "No authentication token available"
            )
            return False
            
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                # Test streaming with a spiritual question
                spiritual_question = "What does the Bhagavad Gita teach about overcoming fear and doubt?"
                
                async with client.stream(
                    "POST",
                    f"{API_BASE}/ask/stream",
                    headers={"Authorization": f"Bearer {self.session_token}"},
                    json={
                        "question": spiritual_question,
                        "category": "spirituality"
                    }
                ) as response:
                    
                    if response.status_code == 200:
                        # Check content type
                        content_type = response.headers.get("content-type", "")
                        if "text/event-stream" not in content_type:
                            self.log_result(
                                "Streaming AI API - Content Type", 
                                False, 
                                f"Expected text/event-stream, got: {content_type}"
                            )
                            return False
                        
                        # Read streaming response
                        tokens_received = 0
                        full_response = ""
                        conversation_id = None
                        
                        async for chunk in response.aiter_text():
                            if chunk.strip():
                                # Parse SSE format
                                for line in chunk.split('\n'):
                                    if line.startswith('data: '):
                                        try:
                                            data = json.loads(line[6:])  # Remove 'data: ' prefix
                                            
                                            if data.get("token"):
                                                tokens_received += 1
                                                full_response += data["token"]
                                            
                                            if data.get("done"):
                                                conversation_id = data.get("conversation_id")
                                                break
                                        except json.JSONDecodeError:
                                            continue
                        
                        if tokens_received > 0:
                            self.log_result(
                                "Streaming AI API - Token Streaming", 
                                True, 
                                f"Received {tokens_received} tokens, total response: {len(full_response)} chars"
                            )
                            
                            if conversation_id:
                                self.log_result(
                                    "Streaming AI API - Conversation Creation", 
                                    True, 
                                    f"Created conversation: {conversation_id}"
                                )
                            
                            return True
                        else:
                            self.log_result(
                                "Streaming AI API - Token Streaming", 
                                False, 
                                "No tokens received in stream"
                            )
                            return False
                            
                    elif response.status_code == 500:
                        # Check for LLM integration errors
                        error_text = await response.aread()
                        self.log_result(
                            "Streaming AI API - LLM Integration", 
                            False, 
                            f"Server error: {error_text.decode()[:200]}"
                        )
                        return False
                    else:
                        self.log_result(
                            "Streaming AI API Test", 
                            False, 
                            f"HTTP {response.status_code}"
                        )
                        return False
                        
        except Exception as e:
            self.log_result(
                "Streaming AI API Test", 
                False, 
                f"Connection error: {str(e)}"
            )
            return False
    
    async def run_llm_integration_tests(self):
        """Run all LLM integration tests"""
        print("🔧 Testing DharmaGuide LLM Integration Fix")
        print(f"Backend URL: {BACKEND_URL}")
        print(f"Testing Emergent LLM API endpoint: https://api.emergent.sh/v1")
        print("=" * 60)
        
        # Step 1: Authenticate
        print("\n🔐 Step 1: Authentication")
        auth_success = await self.test_dev_login()
        
        if not auth_success:
            print("❌ Authentication failed - cannot proceed with LLM tests")
            return False
        
        # Step 2: Test AI Guidance API
        print("\n🤖 Step 2: AI Guidance API (POST /api/ask)")
        ai_success = await self.test_ai_guidance_api()
        
        # Step 3: Test Streaming AI API
        print("\n📡 Step 3: Streaming AI API (POST /api/ask/stream)")
        stream_success = await self.test_streaming_ai_api()
        
        # Summary
        print("\n" + "=" * 60)
        print("LLM INTEGRATION TEST SUMMARY")
        print("=" * 60)
        
        passed_tests = sum(1 for result in self.test_results if result["passed"])
        total_tests = len(self.test_results)
        
        print(f"✅ PASSED: {passed_tests}")
        print(f"❌ FAILED: {total_tests - passed_tests}")
        print(f"TOTAL: {total_tests}")
        
        # Detailed results
        for result in self.test_results:
            status = "✅" if result["passed"] else "❌"
            print(f"{status} {result['test']}")
            if result["details"]:
                print(f"   {result['details']}")
        
        # Overall assessment
        critical_tests_passed = ai_success and stream_success
        
        if critical_tests_passed:
            print("\n🎉 LLM INTEGRATION FIX SUCCESSFUL!")
            print("Both AI guidance and streaming endpoints are working correctly.")
            return True
        else:
            print("\n⚠️ LLM INTEGRATION ISSUES REMAIN")
            if not ai_success:
                print("- AI guidance API (POST /api/ask) is not working")
            if not stream_success:
                print("- Streaming AI API (POST /api/ask/stream) is not working")
            return False

async def main():
    """Main test runner"""
    tester = LLMIntegrationTester()
    success = await tester.run_llm_integration_tests()
    
    if success:
        print("\n✅ All critical LLM integration tests passed!")
        return 0
    else:
        print("\n❌ LLM integration tests failed!")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)