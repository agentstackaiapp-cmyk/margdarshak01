#!/usr/bin/env python3
"""
Direct test of Emergent API endpoint and key
"""

import asyncio
import httpx
import json

async def test_emergent_api():
    """Test the Emergent API directly"""
    
    api_key = "sk-emergent-e66A54795A5827b186"
    base_url = "https://api.emergent.sh/v1"
    
    print(f"Testing Emergent API:")
    print(f"Base URL: {base_url}")
    print(f"API Key: {api_key[:20]}...")
    print("=" * 50)
    
    # Test 1: Check if the endpoint exists
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Try to get models list
            response = await client.get(
                f"{base_url}/models",
                headers={"Authorization": f"Bearer {api_key}"}
            )
            
            print(f"GET /models - Status: {response.status_code}")
            if response.status_code == 200:
                models = response.json()
                print(f"Available models: {len(models.get('data', []))} models")
                for model in models.get('data', [])[:3]:  # Show first 3
                    print(f"  - {model.get('id', 'unknown')}")
            else:
                print(f"Error: {response.text}")
                
    except Exception as e:
        print(f"GET /models failed: {str(e)}")
    
    print()
    
    # Test 2: Try a simple chat completion
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "gpt-4o",
                    "messages": [
                        {"role": "user", "content": "Hello, this is a test message."}
                    ],
                    "max_tokens": 50
                }
            )
            
            print(f"POST /chat/completions - Status: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                content = data.get('choices', [{}])[0].get('message', {}).get('content', '')
                print(f"Response: {content[:100]}...")
                print("✅ API is working!")
            else:
                print(f"Error: {response.text}")
                
                # Check for specific error types
                if response.status_code == 401:
                    print("❌ Authentication failed - API key might be invalid")
                elif response.status_code == 404:
                    print("❌ Endpoint not found - URL might be incorrect")
                elif response.status_code == 403:
                    print("❌ Forbidden - API key might not have access")
                else:
                    print(f"❌ Unexpected error: {response.status_code}")
                
    except Exception as e:
        print(f"POST /chat/completions failed: {str(e)}")

if __name__ == "__main__":
    asyncio.run(test_emergent_api())