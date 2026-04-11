#!/usr/bin/env python3
"""
Advanced Backend API Testing with Simulated Authentication
Tests authenticated endpoints by creating test user and session directly in database.
"""

import asyncio
import httpx
import json
import os
import uuid
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorClient

# Backend URL from environment
BACKEND_URL = "https://bhakti-store-ready.preview.emergentagent.com"
API_BASE = f"{BACKEND_URL}/api"

# MongoDB connection (same as backend)
MONGO_URL = "mongodb://localhost:27017"
DB_NAME = "test_database"

class AdvancedBackendTester:
    def __init__(self):
        self.client = None
        self.db = None
        self.test_user_id = None
        self.test_session_token = None
        self.test_conversation_id = None
        self.results = {
            "database_connection": {"status": "pending", "details": ""},
            "ai_guidance_authenticated": {"status": "pending", "details": ""},
            "conversations_crud": {"status": "pending", "details": ""},
            "llm_integration": {"status": "pending", "details": ""},
            "data_persistence": {"status": "pending", "details": ""}
        }

    async def setup_database_connection(self):
        """Setup database connection for testing"""
        print("🔍 Setting up database connection...")
        try:
            self.client = AsyncIOMotorClient(MONGO_URL)
            self.db = self.client[DB_NAME]
            
            # Test connection
            await self.db.command("ping")
            
            self.results["database_connection"]["status"] = "✅ PASS"
            self.results["database_connection"]["details"] = "Successfully connected to MongoDB database"
            print("✅ Database connection established")
            return True
            
        except Exception as e:
            self.results["database_connection"]["status"] = "❌ FAIL"
            self.results["database_connection"]["details"] = f"Database connection failed: {str(e)}"
            print(f"❌ Database connection failed: {e}")
            return False

    async def create_test_user_and_session(self):
        """Create a test user and session for authenticated testing"""
        print("🔍 Creating test user and session...")
        try:
            # Create test user
            self.test_user_id = f"test_user_{uuid.uuid4().hex[:12]}"
            test_user = {
                "user_id": self.test_user_id,
                "email": "test@dharma.guide",
                "name": "Test Dharma Seeker",
                "picture": None,
                "created_at": datetime.now(timezone.utc)
            }
            
            await self.db.users.insert_one(test_user)
            
            # Create test session
            self.test_session_token = f"test_session_{uuid.uuid4().hex}"
            test_session = {
                "user_id": self.test_user_id,
                "session_token": self.test_session_token,
                "expires_at": datetime.now(timezone.utc) + timedelta(days=1),
                "created_at": datetime.now(timezone.utc)
            }
            
            await self.db.user_sessions.insert_one(test_session)
            
            print("✅ Test user and session created")
            return True
            
        except Exception as e:
            print(f"❌ Failed to create test user: {e}")
            return False

    async def test_ai_guidance_with_auth(self):
        """Test POST /api/ask with valid authentication"""
        print("🔍 Testing AI Guidance with Authentication...")
        try:
            headers = {"Authorization": f"Bearer {self.test_session_token}"}
            
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"{API_BASE}/ask",
                    json={
                        "question": "How can I overcome stress and anxiety according to Hindu scriptures?",
                        "category": "stress"
                    },
                    headers=headers
                )
                
                if response.status_code == 200:
                    data = response.json()
                    required_fields = ["conversation_id", "question", "response", "category", "timestamp"]
                    
                    if all(field in data for field in required_fields):
                        # Check response quality
                        response_text = data["response"]
                        if len(response_text) > 500:  # Should be substantial
                            self.test_conversation_id = data["conversation_id"]
                            self.results["ai_guidance_authenticated"]["status"] = "✅ PASS"
                            self.results["ai_guidance_authenticated"]["details"] = f"AI guidance working perfectly. Generated {len(response_text)} character response with conversation_id: {self.test_conversation_id}"
                            
                            # Test LLM integration quality
                            if any(keyword in response_text.lower() for keyword in ["gita", "scripture", "dharma", "karma", "yoga"]):
                                self.results["llm_integration"]["status"] = "✅ PASS"
                                self.results["llm_integration"]["details"] = f"LLM integration excellent. Response contains scripture-based guidance with {len(response_text)} characters."
                                print(f"✅ AI guidance working with {len(response_text)} char response")
                                print(f"✅ LLM integration producing scripture-based content")
                                return True
                            else:
                                self.results["llm_integration"]["status"] = "⚠️ PARTIAL"
                                self.results["llm_integration"]["details"] = "LLM responding but content may not be scripture-focused"
                                print("⚠️ LLM responding but content quality unclear")
                                return True
                        else:
                            self.results["ai_guidance_authenticated"]["status"] = "❌ FAIL"
                            self.results["ai_guidance_authenticated"]["details"] = f"Response too short: {len(response_text)} characters"
                            print(f"❌ AI response too short: {len(response_text)} chars")
                            return False
                    else:
                        missing = [f for f in required_fields if f not in data]
                        self.results["ai_guidance_authenticated"]["status"] = "❌ FAIL"
                        self.results["ai_guidance_authenticated"]["details"] = f"Missing fields: {missing}"
                        print(f"❌ AI guidance missing fields: {missing}")
                        return False
                else:
                    self.results["ai_guidance_authenticated"]["status"] = "❌ FAIL"
                    self.results["ai_guidance_authenticated"]["details"] = f"HTTP {response.status_code}: {response.text}"
                    print(f"❌ AI guidance failed: {response.status_code} - {response.text}")
                    return False
                    
        except Exception as e:
            self.results["ai_guidance_authenticated"]["status"] = "❌ ERROR"
            self.results["ai_guidance_authenticated"]["details"] = f"Exception: {str(e)}"
            print(f"❌ AI guidance error: {e}")
            return False

    async def test_conversations_crud_operations(self):
        """Test conversation CRUD operations with authentication"""
        print("🔍 Testing Conversation CRUD Operations...")
        try:
            headers = {"Authorization": f"Bearer {self.test_session_token}"}
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Test GET /api/conversations (list)
                response = await client.get(f"{API_BASE}/conversations", headers=headers)
                
                if response.status_code == 200:
                    conversations = response.json()
                    print(f"✅ Conversations list retrieved: {len(conversations)} conversations")
                    
                    if self.test_conversation_id:
                        # Test GET /api/conversations/{id} (detail)
                        response2 = await client.get(
                            f"{API_BASE}/conversations/{self.test_conversation_id}",
                            headers=headers
                        )
                        
                        if response2.status_code == 200:
                            conversation = response2.json()
                            if "messages" in conversation and len(conversation["messages"]) >= 2:
                                print("✅ Conversation detail retrieved with messages")
                                
                                # Test DELETE /api/conversations/{id}
                                response3 = await client.delete(
                                    f"{API_BASE}/conversations/{self.test_conversation_id}",
                                    headers=headers
                                )
                                
                                if response3.status_code == 200:
                                    self.results["conversations_crud"]["status"] = "✅ PASS"
                                    self.results["conversations_crud"]["details"] = "All CRUD operations working: list, detail, and delete conversations successfully"
                                    
                                    self.results["data_persistence"]["status"] = "✅ PASS"
                                    self.results["data_persistence"]["details"] = "Data persistence working correctly. Conversations and messages stored and retrieved properly"
                                    
                                    print("✅ Conversation deleted successfully")
                                    print("✅ Data persistence working correctly")
                                    return True
                                else:
                                    self.results["conversations_crud"]["status"] = "❌ FAIL"
                                    self.results["conversations_crud"]["details"] = f"Delete failed: {response3.status_code}"
                                    print(f"❌ Conversation delete failed: {response3.status_code}")
                                    return False
                            else:
                                self.results["conversations_crud"]["status"] = "❌ FAIL"
                                self.results["conversations_crud"]["details"] = "Conversation detail missing messages"
                                print("❌ Conversation detail missing messages")
                                return False
                        else:
                            self.results["conversations_crud"]["status"] = "❌ FAIL"
                            self.results["conversations_crud"]["details"] = f"Conversation detail failed: {response2.status_code}"
                            print(f"❌ Conversation detail failed: {response2.status_code}")
                            return False
                    else:
                        self.results["conversations_crud"]["status"] = "⚠️ PARTIAL"
                        self.results["conversations_crud"]["details"] = "List working but no conversation to test detail/delete"
                        print("⚠️ No conversation ID to test detail/delete")
                        return True
                else:
                    self.results["conversations_crud"]["status"] = "❌ FAIL"
                    self.results["conversations_crud"]["details"] = f"Conversations list failed: {response.status_code}"
                    print(f"❌ Conversations list failed: {response.status_code}")
                    return False
                    
        except Exception as e:
            self.results["conversations_crud"]["status"] = "❌ ERROR"
            self.results["conversations_crud"]["details"] = f"Exception: {str(e)}"
            print(f"❌ Conversations CRUD error: {e}")
            return False

    async def cleanup_test_data(self):
        """Clean up test data"""
        print("🔍 Cleaning up test data...")
        try:
            if self.db and self.test_user_id:
                await self.db.users.delete_one({"user_id": self.test_user_id})
                await self.db.user_sessions.delete_one({"user_id": self.test_user_id})
                await self.db.conversations.delete_many({"user_id": self.test_user_id})
                print("✅ Test data cleaned up")
            
            if self.client:
                self.client.close()
                
        except Exception as e:
            print(f"⚠️ Cleanup warning: {e}")

    async def run_advanced_tests(self):
        """Run advanced backend tests with authentication"""
        print("🚀 Starting Advanced Backend API Testing with Authentication")
        print("=" * 80)
        
        try:
            # Setup
            if not await self.setup_database_connection():
                return False
            
            if not await self.create_test_user_and_session():
                return False
            
            # Run authenticated tests
            await self.test_ai_guidance_with_auth()
            await self.test_conversations_crud_operations()
            
            print("\n" + "=" * 80)
            print("📊 ADVANCED BACKEND TEST RESULTS")
            print("=" * 80)
            
            total_tests = len(self.results)
            passed_tests = sum(1 for result in self.results.values() if result["status"].startswith("✅"))
            failed_tests = sum(1 for result in self.results.values() if result["status"].startswith("❌"))
            
            for test_name, result in self.results.items():
                print(f"{result['status']} {test_name.replace('_', ' ').title()}: {result['details']}")
            
            print(f"\n📈 ADVANCED RESULTS: {passed_tests}/{total_tests} tests passed")
            
            return failed_tests == 0
            
        finally:
            await self.cleanup_test_data()

async def main():
    """Main advanced test execution"""
    tester = AdvancedBackendTester()
    success = await tester.run_advanced_tests()
    
    if success:
        print("\n🎉 ADVANCED BACKEND TESTING COMPLETE - ALL SYSTEMS FUNCTIONAL!")
    else:
        print("\n❌ Some advanced tests failed - see details above")
    
    return success

if __name__ == "__main__":
    asyncio.run(main())