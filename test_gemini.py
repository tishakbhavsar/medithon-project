#!/usr/bin/env python
import os
from dotenv import load_dotenv

# Load .env
load_dotenv()

api_key = os.getenv('GEMINI_API_KEY')
print(f"API Key loaded: {api_key[:20] if api_key else 'NOT FOUND'}...")

try:
    import google.generativeai as genai
    print("✓ Gemini library imported")
    
    if not api_key:
        print("✗ No API key found in .env")
        exit(1)
    
    genai.configure(api_key=api_key)
    print("✓ Gemini configured")
    
    model = genai.GenerativeModel('gemini-2.0-flash')
    print("✓ Model instantiated")
    
    response = model.generate_content("Say hello")
    print(f"✓ Test response: {response.text}")
    
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
