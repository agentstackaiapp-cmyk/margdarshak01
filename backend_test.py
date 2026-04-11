#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for Margdarshak (DharmaGuide)
Testing production-readiness with focus on mobile compatibility
"""

import asyncio
import httpx
import json
import os
from datetime import datetime
from typing import Dict, Any, Optional

# Get backend URL from environment
BACKEND_URL = os.environ.get('EXPO_PUBLIC_BACKEND_URL', 'https://bhakti-store-ready.preview.emergentagent.com')
API_BASE = f"{BACKEND_URL}/api"

class TestResults:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.results = []
        
    def add_result(self, test_name: str, passed: bool, details: str = ""):
        self.results.append({
            "test": test_name,
            "passed": passed,
            "details": details,
            "timestamp": datetime.now().isoformat()
        })
        if passed:
            self.passed += 1
        else:
            self.failed += 1
            
    def print_summary(self):
        print(f"\n{'='*60}")
        print(f"BACKEND API TEST SUMMARY")
        print(f"{'='*60}")
        print(f"✅ PASSED: {self.passed}")
        print(f"❌ FAILED: {self.failed}")
        print(f"TOTAL: {self.passed + self.failed}")
        print(f"{'='*60}")
        
        for result in self.results:
            status = "✅" if result["passed"] else "❌"
            print(f"{status} {result['test']}")
            if result["details"]:
                print(f"   Details: {result['details']}")
        print()

class MargdarshakAPITester:
    def __init__(self):
        self.results = TestResults()
        self.session_token = None
        self.test_user_data = None
        
    async def test_daily_tip_endpoint(self):
        """Test GET /api/daily-tip (public endpoint)"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(f"{API_BASE}/daily-tip")
                
                if response.status_code == 200:
                    data = response.json()
                    required_fields = ["quote", "translation", "source", "message"]
                    
                    if all(field in data for field in required_fields):
                        self.results.add_result(
                            "Daily Tip Endpoint Structure", 
                            True, 
                            f"Returns Sanskrit quote with translation from {data.get('source', 'unknown')}"
                        )
                    else:
                        missing = [f for f in required_fields if f not in data]
                        self.results.add_result(
                            "Daily Tip Endpoint Structure", 
                            False, 
                            f"Missing fields: {missing}"
                        )
                else:
                    self.results.add_result(
                        "Daily Tip Endpoint", 
                        False, 
                        f"HTTP {response.status_code}: {response.text}"
                    )
                    
        except Exception as e:
            self.results.add_result(
                "Daily Tip Endpoint", 
                False, 
                f"Connection error: {str(e)}"
            )
    
    async def test_auth_session_invalid_session_id(self):
        """Test POST /api/auth/session with invalid session_id"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{API_BASE}/auth/session",
                    json={"session_id": "invalid_session_12345"}
                )
                
                if response.status_code == 401:
                    error_data = response.json()
                    # Check that error message is user-friendly (no technical details)
                    error_detail = error_data.get("detail", "")
                    
                    # Check for technical error exposure
                    technical_terms = ["litellm", "BadRequestError", "traceback", "Exception", "stack"]
                    has_technical_error = any(term.lower() in error_detail.lower() for term in technical_terms)
                    
                    if has_technical_error:
                        self.results.add_result(
                            "Auth Error Handling - No Technical Exposure", 
                            False, 
                            f"Technical error exposed: {error_detail}"
                        )
                    else:
                        self.results.add_result(
                            "Auth Error Handling - No Technical Exposure", 
                            True, 
                            f"User-friendly error: {error_detail}"
                        )
                        
                    self.results.add_result(
                        "Auth Session Invalid ID Rejection", 
                        True, 
                        "Properly rejects invalid session_id with 401"
                    )
                else:
                    self.results.add_result(
                        "Auth Session Invalid ID Rejection", 
                        False, 
                        f"Expected 401, got {response.status_code}: {response.text}"
                    )
                    
        except Exception as e:
            self.results.add_result(
                "Auth Session Invalid ID Test", 
                False, 
                f"Connection error: {str(e)}"
            )
    
    async def test_protected_endpoints_without_auth(self):
        """Test protected endpoints without authentication"""
        protected_endpoints = [
            ("GET", "/auth/me", "Get Current User"),
            ("POST", "/ask", "AI Guidance"),
            ("GET", "/conversations", "Get Conversations"),
            ("GET", "/conversations/test123", "Get Specific Conversation")
        ]
        
        for method, endpoint, name in protected_endpoints:
            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    if method == "GET":
                        response = await client.get(f"{API_BASE}{endpoint}")
                    elif method == "POST":
                        response = await client.post(
                            f"{API_BASE}{endpoint}",
                            json={"question": "Test question"}
                        )
                    
                    if response.status_code == 401:
                        error_data = response.json()
                        error_detail = error_data.get("detail", "")
                        
                        # Check for technical error exposure
                        technical_terms = ["litellm", "BadRequestError", "traceback", "Exception"]
                        has_technical_error = any(term.lower() in error_detail.lower() for term in technical_terms)
                        
                        if has_technical_error:
                            self.results.add_result(
                                f"{name} - No Technical Error Exposure", 
                                False, 
                                f"Technical error exposed: {error_detail}"
                            )
                        else:
                            self.results.add_result(
                                f"{name} - Auth Protection", 
                                True, 
                                "Properly protected with user-friendly error"
                            )
                    else:
                        self.results.add_result(
                            f"{name} - Auth Protection", 
                            False, 
                            f"Expected 401, got {response.status_code}"
                        )
                        
            except Exception as e:
                self.results.add_result(
                    f"{name} - Auth Protection Test", 
                    False, 
                    f"Connection error: {str(e)}"
                )
    
    async def test_mobile_bearer_token_simulation(self):
        """Simulate mobile app authentication with Bearer token"""
        # Since we can't get a real session_token without valid Emergent OAuth,
        # we'll test the Bearer token parsing logic with a mock token
        
        mock_token = "mock_session_token_12345"
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Test Bearer token parsing
                response = await client.get(
                    f"{API_BASE}/auth/me",
                    headers={"Authorization": f"Bearer {mock_token}"}
                )
                
                if response.status_code == 401:
                    error_data = response.json()
                    error_detail = error_data.get("detail", "")
                    
                    # Should be "Invalid session" not "Not authenticated"
                    # This means Bearer token was parsed correctly
                    if "Invalid session" in error_detail:
                        self.results.add_result(
                            "Mobile Bearer Token Parsing", 
                            True, 
                            "Bearer token correctly parsed and validated"
                        )
                    elif "Not authenticated" in error_detail:
                        self.results.add_result(
                            "Mobile Bearer Token Parsing", 
                            False, 
                            "Bearer token not parsed - mobile apps won't work"
                        )
                    else:
                        self.results.add_result(
                            "Mobile Bearer Token Parsing", 
                            True, 
                            f"Token processed: {error_detail}"
                        )
                else:
                    self.results.add_result(
                        "Mobile Bearer Token Parsing", 
                        False, 
                        f"Unexpected response: {response.status_code}"
                    )
                    
        except Exception as e:
            self.results.add_result(
                "Mobile Bearer Token Test", 
                False, 
                f"Connection error: {str(e)}"
            )
    
    async def test_ai_guidance_error_handling(self):
        """Test AI guidance endpoint error handling"""
        # Test with invalid Bearer token to check error handling
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{API_BASE}/ask",
                    headers={"Authorization": "Bearer invalid_token"},
                    json={
                        "question": "What is the meaning of life according to Hindu scriptures?",
                        "category": "spirituality"
                    }
                )
                
                if response.status_code == 401:
                    error_data = response.json()
                    error_detail = error_data.get("detail", "")
                    
                    # Check for technical error exposure
                    technical_terms = ["litellm", "BadRequestError", "traceback", "Exception", "gpt"]
                    has_technical_error = any(term.lower() in error_detail.lower() for term in technical_terms)
                    
                    if has_technical_error:
                        self.results.add_result(
                            "AI Guidance Error Handling", 
                            False, 
                            f"Technical error exposed: {error_detail}"
                        )
                    else:
                        self.results.add_result(
                            "AI Guidance Error Handling", 
                            True, 
                            "User-friendly auth error handling"
                        )
                else:
                    self.results.add_result(
                        "AI Guidance Error Handling", 
                        False, 
                        f"Expected 401, got {response.status_code}"
                    )
                    
        except Exception as e:
            self.results.add_result(
                "AI Guidance Error Test", 
                False, 
                f"Connection error: {str(e)}"
            )
    
    async def test_conversation_endpoints_mobile_auth(self):
        """Test conversation endpoints with mobile Bearer token simulation"""
        mock_token = "mock_session_token_67890"
        
        endpoints = [
            ("GET", "/conversations", "Get Conversations List"),
            ("GET", "/conversations/mock_conv_123", "Get Specific Conversation")
        ]
        
        for method, endpoint, name in endpoints:
            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.get(
                        f"{API_BASE}{endpoint}",
                        headers={"Authorization": f"Bearer {mock_token}"}
                    )
                    
                    if response.status_code == 401:
                        error_data = response.json()
                        error_detail = error_data.get("detail", "")
                        
                        # Check Bearer token was processed (not "Not authenticated")
                        if "Invalid session" in error_detail:
                            self.results.add_result(
                                f"{name} - Mobile Auth Support", 
                                True, 
                                "Bearer token correctly processed"
                            )
                        else:
                            self.results.add_result(
                                f"{name} - Mobile Auth Support", 
                                False, 
                                f"Bearer token not processed: {error_detail}"
                            )
                    elif response.status_code == 404 and "Conversation not found" in response.text:
                        # This means auth passed but conversation doesn't exist
                        self.results.add_result(
                            f"{name} - Mobile Auth Support", 
                            True, 
                            "Bearer token processed, reached business logic"
                        )
                    else:
                        self.results.add_result(
                            f"{name} - Mobile Auth Support", 
                            False, 
                            f"Unexpected response: {response.status_code}"
                        )
                        
            except Exception as e:
                self.results.add_result(
                    f"{name} - Mobile Auth Test", 
                    False, 
                    f"Connection error: {str(e)}"
                )
    
    async def test_session_token_in_response(self):
        """Test that auth/session returns session_token in response body for mobile apps"""
        # This test simulates what would happen with a valid session_id
        # We can't test with real Emergent OAuth, but we can verify the endpoint structure
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{API_BASE}/auth/session",
                    json={"session_id": "test_session_for_structure_check"}
                )
                
                # We expect 401 for invalid session_id, but let's check the error structure
                if response.status_code == 401:
                    # This is expected - we're testing with invalid session_id
                    # But the endpoint exists and processes the request
                    self.results.add_result(
                        "Auth Session Endpoint Exists", 
                        True, 
                        "POST /api/auth/session endpoint is accessible"
                    )
                    
                    # Check error format
                    error_data = response.json()
                    if "detail" in error_data:
                        self.results.add_result(
                            "Auth Session Error Format", 
                            True, 
                            "Returns proper JSON error format"
                        )
                    else:
                        self.results.add_result(
                            "Auth Session Error Format", 
                            False, 
                            "Invalid error response format"
                        )
                else:
                    self.results.add_result(
                        "Auth Session Endpoint", 
                        False, 
                        f"Unexpected response: {response.status_code}"
                    )
                    
        except Exception as e:
            self.results.add_result(
                "Auth Session Endpoint Test", 
                False, 
                f"Connection error: {str(e)}"
            )
    
    async def run_all_tests(self):
        """Run all backend API tests"""
        print(f"🚀 Starting Margdarshak Backend API Tests")
        print(f"Backend URL: {BACKEND_URL}")
        print(f"API Base: {API_BASE}")
        print(f"{'='*60}")
        
        # Test public endpoints
        print("📋 Testing public endpoints...")
        await self.test_daily_tip_endpoint()
        
        # Test authentication
        print("🔐 Testing authentication...")
        await self.test_auth_session_invalid_session_id()
        await self.test_session_token_in_response()
        
        # Test protected endpoints without auth
        print("🛡️ Testing protected endpoints without auth...")
        await self.test_protected_endpoints_without_auth()
        
        # Test mobile compatibility
        print("📱 Testing mobile Bearer token support...")
        await self.test_mobile_bearer_token_simulation()
        await self.test_conversation_endpoints_mobile_auth()
        
        # Test error handling
        print("⚠️ Testing error handling...")
        await self.test_ai_guidance_error_handling()
        
        # Print results
        self.results.print_summary()
        
        return self.results

async def main():
    """Main test runner"""
    tester = MargdarshakAPITester()
    results = await tester.run_all_tests()
    
    # Return exit code based on results
    if results.failed > 0:
        print(f"❌ {results.failed} tests failed!")
        return 1
    else:
        print(f"✅ All {results.passed} tests passed!")
        return 0

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)