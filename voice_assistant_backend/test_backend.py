#!/usr/bin/env python3
"""
Test script for Voice Assistant Backend
"""

import requests
import json
import time

BASE_URL = "http://127.0.0.1:8001"

def test_health():
    """Test health endpoint."""
    print("Testing health endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"Health check: {response.status_code}")
        print(f"Response: {response.json()}")
        return response.status_code == 200
    except Exception as e:
        print(f"Health check failed: {e}")
        return False

def test_stt_status():
    """Test STT status endpoint."""
    print("\nTesting STT status...")
    try:
        response = requests.get(f"{BASE_URL}/api/v1/stt/status")
        print(f"STT status: {response.status_code}")
        print(f"Response: {response.json()}")
        return response.status_code == 200
    except Exception as e:
        print(f"STT status failed: {e}")
        return False

def test_tts_status():
    """Test TTS status endpoint."""
    print("\nTesting TTS status...")
    try:
        response = requests.get(f"{BASE_URL}/api/v1/tts/status")
        print(f"TTS status: {response.status_code}")
        print(f"Response: {response.json()}")
        return response.status_code == 200
    except Exception as e:
        print(f"TTS status failed: {e}")
        return False

def test_plugins_status():
    """Test plugins status endpoint."""
    print("\nTesting plugins status...")
    try:
        response = requests.get(f"{BASE_URL}/api/v1/plugins/status")
        print(f"Plugins status: {response.status_code}")
        print(f"Response: {response.json()}")
        return response.status_code == 200
    except Exception as e:
        print(f"Plugins status failed: {e}")
        return False

def test_tts_synthesis():
    """Test TTS synthesis."""
    print("\nTesting TTS synthesis...")
    try:
        data = {
            "text": "Hello, this is a test of the voice assistant backend.",
            "language": "en",
            "slow": False
        }
        response = requests.post(f"{BASE_URL}/api/v1/tts/synthesize-info", json=data)
        print(f"TTS synthesis: {response.status_code}")
        print(f"Response: {response.json()}")
        return response.status_code == 200
    except Exception as e:
        print(f"TTS synthesis failed: {e}")
        return False

def test_api_key_generation():
    """Test API key generation."""
    print("\nTesting API key generation...")
    try:
        data = {
            "user_id": "test_user",
            "permissions": ["read", "write"]
        }
        response = requests.post(f"{BASE_URL}/api/v1/auth/generate-key", json=data)
        print(f"API key generation: {response.status_code}")
        result = response.json()
        print(f"Response: {result}")
        return response.status_code == 200 and result.get("success", False)
    except Exception as e:
        print(f"API key generation failed: {e}")
        return False

def main():
    """Run all tests."""
    print("Voice Assistant Backend Test Suite")
    print("=" * 40)
    
    tests = [
        ("Health Check", test_health),
        ("STT Status", test_stt_status),
        ("TTS Status", test_tts_status),
        ("Plugins Status", test_plugins_status),
        ("TTS Synthesis", test_tts_synthesis),
        ("API Key Generation", test_api_key_generation),
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        success = test_func()
        results.append((test_name, success))
        time.sleep(1)  # Small delay between tests
    
    print("\n" + "="*60)
    print("TEST RESULTS SUMMARY")
    print("="*60)
    
    passed = 0
    for test_name, success in results:
        status = "PASS" if success else "FAIL"
        print(f"{test_name}: {status}")
        if success:
            passed += 1
    
    print(f"\nTotal: {passed}/{len(results)} tests passed")
    
    if passed == len(results):
        print("🎉 All tests passed! Backend is working correctly.")
    else:
        print("❌ Some tests failed. Check the backend logs for details.")

if __name__ == "__main__":
    main() 