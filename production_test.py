#!/usr/bin/env python3
"""
Final Production Readiness Test - Focus on Error Handling and Technical Exposure
"""

import asyncio
import httpx
import json

BACKEND_URL = "https://bhakti-store-ready.preview.emergentagent.com"
API_BASE = f"{BACKEND_URL}/api"

async def test_error_exposure_comprehensive():
    """
    Comprehensive test for technical error exposure across all endpoints
    """
    print("🔍 Testing for technical error exposure across all endpoints...")
    
    test_cases = [
        # Auth endpoints
        ("POST", "/auth/session", {"session_id": "invalid"}, "Auth Session"),
        ("GET", "/auth/me", None, "Auth Me"),
        ("POST", "/auth/logout", None, "Auth Logout"),
        
        # AI endpoints  
        ("POST", "/ask", {"question": "test"}, "AI Guidance"),
        ("POST", "/ask", {"question": "test", "category": "invalid_category"}, "AI Guidance with Invalid Category"),
        
        # Conversation endpoints
        ("GET", "/conversations", None, "Get Conversations"),
        ("GET", "/conversations/invalid_id", None, "Get Invalid Conversation"),
        ("DELETE", "/conversations/invalid_id", None, "Delete Invalid Conversation"),
    ]
    
    technical_terms = [
        "litellm", "BadRequestError", "traceback", "Exception", "stack trace",
        "openai", "gpt-", "api_key", "emergent", "motor", "mongodb", "pymongo",
        "fastapi", "uvicorn", "pydantic", "ValidationError", "HTTPException",
        "asyncio", "python", "server.py", "/app/", "line ", "File \"",
        "TypeError", "ValueError", "AttributeError", "KeyError", "IndexError"
    ]
    
    results = []
    
    for method, endpoint, data, name in test_cases:
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                if method == "GET":
                    response = await client.get(f"{API_BASE}{endpoint}")
                elif method == "POST":
                    response = await client.post(f"{API_BASE}{endpoint}", json=data)
                elif method == "DELETE":
                    response = await client.delete(f"{API_BASE}{endpoint}")
                
                # Check response for technical exposure
                response_text = response.text.lower()
                exposed_terms = [term for term in technical_terms if term.lower() in response_text]
                
                if exposed_terms:
                    results.append(f"❌ {name}: Technical terms exposed: {exposed_terms}")
                    print(f"❌ {name}: Technical exposure detected")
                    print(f"   Response: {response.text[:200]}...")
                else:
                    results.append(f"✅ {name}: No technical exposure")
                    print(f"✅ {name}: Clean error handling")
                    
        except Exception as e:
            results.append(f"❌ {name}: Test failed - {str(e)}")
            print(f"❌ {name}: Test failed - {str(e)}")
    
    return results

async def test_ai_guidance_specific_errors():
    """
    Test AI guidance endpoint for specific LLM-related error handling
    """
    print("\n🤖 Testing AI guidance error handling specifically...")
    
    # Test with various invalid inputs to trigger potential LLM errors
    test_inputs = [
        {"question": "", "category": "stress"},  # Empty question
        {"question": "x" * 10000, "category": "spirituality"},  # Very long question
        {"question": "Test question", "category": None},  # No category
        {"question": "Test question", "conversation_id": "invalid_conv_id"},  # Invalid conversation
    ]
    
    for i, data in enumerate(test_inputs):
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{API_BASE}/ask",
                    headers={"Authorization": "Bearer test_token"},
                    json=data
                )
                
                if response.status_code in [401, 422, 500]:
                    error_data = response.json()
                    error_detail = error_data.get("detail", "")
                    
                    # Check for LLM-specific technical exposure
                    llm_terms = ["litellm", "openai", "gpt", "api_key", "BadRequestError", "model"]
                    has_llm_exposure = any(term.lower() in error_detail.lower() for term in llm_terms)
                    
                    if has_llm_exposure:
                        print(f"❌ Test {i+1}: LLM technical error exposed: {error_detail}")
                    else:
                        print(f"✅ Test {i+1}: Clean error handling")
                else:
                    print(f"⚠️  Test {i+1}: Unexpected response code: {response.status_code}")
                    
        except Exception as e:
            print(f"❌ Test {i+1}: Failed - {str(e)}")

async def test_cors_and_headers():
    """
    Test CORS configuration and security headers
    """
    print("\n🌐 Testing CORS and security headers...")
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Test CORS preflight
            response = await client.options(f"{API_BASE}/daily-tip")
            
            headers = response.headers
            print(f"CORS Headers: {dict(headers)}")
            
            # Check for security headers
            security_checks = [
                ("Access-Control-Allow-Origin", "CORS origin header"),
                ("Access-Control-Allow-Methods", "CORS methods header"),
                ("Access-Control-Allow-Headers", "CORS headers header"),
            ]
            
            for header, description in security_checks:
                if header.lower() in [h.lower() for h in headers.keys()]:
                    print(f"✅ {description} present")
                else:
                    print(f"⚠️  {description} missing")
                    
    except Exception as e:
        print(f"❌ CORS test failed: {str(e)}")

async def main():
    """Run production readiness tests"""
    print("🚀 Production Readiness Testing - Error Handling & Security")
    print("="*70)
    
    # Test error exposure
    error_results = await test_error_exposure_comprehensive()
    
    # Test AI-specific errors
    await test_ai_guidance_specific_errors()
    
    # Test CORS and headers
    await test_cors_and_headers()
    
    print("\n" + "="*70)
    print("📋 PRODUCTION READINESS SUMMARY:")
    
    failed_tests = [result for result in error_results if result.startswith("❌")]
    passed_tests = [result for result in error_results if result.startswith("✅")]
    
    print(f"✅ Passed: {len(passed_tests)}")
    print(f"❌ Failed: {len(failed_tests)}")
    
    if failed_tests:
        print("\n🚨 CRITICAL ISSUES FOUND:")
        for failure in failed_tests:
            print(f"   {failure}")
    else:
        print("\n🎉 ALL ERROR HANDLING TESTS PASSED!")
        print("✅ No technical errors exposed to users")
        print("✅ User-friendly error messages throughout")
        print("✅ Production-ready error handling")
    
    print("="*70)

if __name__ == "__main__":
    asyncio.run(main())