#!/usr/bin/env python3
"""
Test script to verify environment variable loading
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables the same way as server.py
ROOT_DIR = Path(__file__).parent / "backend"
load_dotenv(ROOT_DIR / '.env')

print("Environment Variables:")
print(f"LLM_MODEL: {os.environ.get('LLM_MODEL', 'NOT_SET')}")
print(f"EMERGENT_LLM_KEY: {os.environ.get('EMERGENT_LLM_KEY', 'NOT_SET')}")
print(f"MONGO_URL: {os.environ.get('MONGO_URL', 'NOT_SET')}")

# Test LiteLLM model parsing
import litellm

model = os.environ.get('LLM_MODEL', 'gpt-4o')
print(f"\nLiteLLM will use model: {model}")

# Check if it's a valid OpenAI-compatible model format
if model.startswith('openai/'):
    print("✅ Model format is correct for OpenAI-compatible endpoints")
else:
    print("❌ Model format needs 'openai/' prefix for OpenAI-compatible endpoints")