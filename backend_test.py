#!/usr/bin/env python3
"""
Backend API Testing Suite for Haply Chatbot MVP
Tests all FastAPI endpoints according to the review requirements.
"""

import requests
import json
import os
import sys
from typing import Dict, Any, Optional

# Use the frontend environment variable for the backend URL
BACKEND_BASE_URL = "https://hoachat.preview.emergentagent.com"
TEST_DOCUMENT_URL = "https://customer-assets.emergentagent.com/job_hoachat/artifacts/49p4wyym_happily%20data.docx"

class BackendTester:
    def __init__(self):
        self.base_url = BACKEND_BASE_URL
        self.session = requests.Session()
        self.session.timeout = 30
        # Add Origin header to simulate browser requests for CORS testing
        self.session.headers.update({"Origin": "https://example.com"})
        self.test_results = []
        
    def log_test(self, test_name: str, success: bool, details: str, response_data: Optional[Dict] = None):
        """Log test results"""
        result = {
            "test": test_name,
            "success": success,
            "details": details,
            "response_data": response_data
        }
        self.test_results.append(result)
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}: {details}")
        if response_data:
            print(f"   Response: {json.dumps(response_data, indent=2)}")
        print()

    def test_health_endpoint(self):
        """Test GET /health endpoint"""
        try:
            # Health endpoint is not prefixed with /api, so test on internal port
            # In production, this would be accessible via a different route
            response = self.session.get("http://localhost:8001/health")
            
            # Check status code
            if response.status_code != 200:
                self.log_test("Health Endpoint - Status Code", False, 
                            f"Expected 200, got {response.status_code}")
                return False
                
            # Check response format
            try:
                data = response.json()
            except json.JSONDecodeError:
                self.log_test("Health Endpoint - JSON Format", False, 
                            "Response is not valid JSON")
                return False
                
            # Check required fields
            required_fields = ["ok", "model", "has_key"]
            missing_fields = [field for field in required_fields if field not in data]
            
            if missing_fields:
                self.log_test("Health Endpoint - Required Fields", False, 
                            f"Missing fields: {missing_fields}", data)
                return False
                
            # Check field types
            if not isinstance(data["ok"], bool):
                self.log_test("Health Endpoint - Field Types", False, 
                            "'ok' field should be boolean", data)
                return False
                
            if not isinstance(data["model"], str):
                self.log_test("Health Endpoint - Field Types", False, 
                            "'model' field should be string", data)
                return False
                
            if not isinstance(data["has_key"], bool):
                self.log_test("Health Endpoint - Field Types", False, 
                            "'has_key' field should be boolean", data)
                return False
                
            # Check CORS headers
            cors_headers = {
                "access-control-allow-origin": "*",
                "access-control-allow-methods": "*",
                "access-control-allow-headers": "*"
            }
            
            missing_cors = []
            for header, expected_value in cors_headers.items():
                actual_value = response.headers.get(header, "").lower()
                if expected_value == "*" and "*" not in actual_value:
                    missing_cors.append(header)
                    
            if missing_cors:
                self.log_test("Health Endpoint - CORS Headers", False, 
                            f"Missing or incorrect CORS headers: {missing_cors}")
            else:
                self.log_test("Health Endpoint - CORS Headers", True, 
                            "All CORS headers present and correct")
                
            self.log_test("Health Endpoint - Complete", True, 
                        "All checks passed", data)
            return True
            
        except requests.exceptions.RequestException as e:
            self.log_test("Health Endpoint - Connection", False, 
                        f"Request failed: {str(e)}")
            return False

    def test_ingest_endpoint(self):
        """Test POST /api/ingest endpoint"""
        try:
            payload = {"url": TEST_DOCUMENT_URL}
            response = self.session.post(f"{self.base_url}/api/ingest", json=payload)
            
            # Check status code
            if response.status_code != 200:
                self.log_test("Ingest Endpoint - Status Code", False, 
                            f"Expected 200, got {response.status_code}. Response: {response.text}")
                return False
                
            # Check response format
            try:
                data = response.json()
            except json.JSONDecodeError:
                self.log_test("Ingest Endpoint - JSON Format", False, 
                            "Response is not valid JSON")
                return False
                
            # Check required fields
            if "ok" not in data or "chunks" not in data:
                self.log_test("Ingest Endpoint - Required Fields", False, 
                            "Missing 'ok' or 'chunks' fields", data)
                return False
                
            # Check field values
            if data["ok"] is not True:
                self.log_test("Ingest Endpoint - OK Field", False, 
                            "'ok' field should be True", data)
                return False
                
            if not isinstance(data["chunks"], int) or data["chunks"] <= 0:
                self.log_test("Ingest Endpoint - Chunks Count", False, 
                            "'chunks' should be positive integer", data)
                return False
                
            self.log_test("Ingest Endpoint - Complete", True, 
                        f"Successfully ingested {data['chunks']} chunks", data)
            
            # Test duplicate ingest (should still work)
            response2 = self.session.post(f"{self.base_url}/api/ingest", json=payload)
            if response2.status_code == 200:
                data2 = response2.json()
                self.log_test("Ingest Endpoint - Duplicate", True, 
                            "Duplicate ingest handled correctly", data2)
            else:
                self.log_test("Ingest Endpoint - Duplicate", False, 
                            f"Duplicate ingest failed with status {response2.status_code}")
                
            return True
            
        except requests.exceptions.RequestException as e:
            self.log_test("Ingest Endpoint - Connection", False, 
                        f"Request failed: {str(e)}")
            return False

    def test_chat_endpoint(self):
        """Test POST /api/chat endpoint"""
        try:
            # First check if EMERGENT_LLM_KEY is configured by checking health endpoint
            health_response = self.session.get(f"{self.base_url}/health")
            has_key = False
            if health_response.status_code == 200:
                health_data = health_response.json()
                has_key = health_data.get("has_key", False)
            
            payload = {
                "messages": [
                    {"role": "user", "content": "What is Haply and how does it help HOA boards?"}
                ],
                "stream": False
            }
            
            response = self.session.post(f"{self.base_url}/api/chat", json=payload)
            
            if has_key:
                # Key is configured, expect successful response
                if response.status_code != 200:
                    self.log_test("Chat Endpoint - Status Code (With Key)", False, 
                                f"Expected 200, got {response.status_code}. Response: {response.text}")
                    return False
                    
                try:
                    data = response.json()
                except json.JSONDecodeError:
                    self.log_test("Chat Endpoint - JSON Format", False, 
                                "Response is not valid JSON")
                    return False
                    
                # Check required fields
                required_fields = ["message", "model", "context_snippets"]
                missing_fields = [field for field in required_fields if field not in data]
                
                if missing_fields:
                    self.log_test("Chat Endpoint - Required Fields", False, 
                                f"Missing fields: {missing_fields}", data)
                    return False
                    
                # Check field types
                if not isinstance(data["message"], str):
                    self.log_test("Chat Endpoint - Message Type", False, 
                                "'message' should be string", data)
                    return False
                    
                if not isinstance(data["model"], str):
                    self.log_test("Chat Endpoint - Model Type", False, 
                                "'model' should be string", data)
                    return False
                    
                if not isinstance(data["context_snippets"], list):
                    self.log_test("Chat Endpoint - Context Type", False, 
                                "'context_snippets' should be array", data)
                    return False
                    
                self.log_test("Chat Endpoint - Complete (With Key)", True, 
                            f"Chat successful with model {data['model']}", 
                            {"message_length": len(data["message"]), 
                             "context_count": len(data["context_snippets"])})
                             
            else:
                # Key is not configured, expect 500 error
                if response.status_code != 500:
                    self.log_test("Chat Endpoint - Status Code (No Key)", False, 
                                f"Expected 500, got {response.status_code}")
                    return False
                    
                try:
                    data = response.json()
                    if "detail" not in data or "EMERGENT_LLM_KEY" not in data["detail"]:
                        self.log_test("Chat Endpoint - Error Message", False, 
                                    "Error message should mention EMERGENT_LLM_KEY", data)
                        return False
                except json.JSONDecodeError:
                    self.log_test("Chat Endpoint - Error Format", False, 
                                "Error response is not valid JSON")
                    return False
                    
                self.log_test("Chat Endpoint - Complete (No Key)", True, 
                            "Correctly returned 500 when key not configured", data)
                            
            return True
            
        except requests.exceptions.RequestException as e:
            self.log_test("Chat Endpoint - Connection", False, 
                        f"Request failed: {str(e)}")
            return False

    def test_cors_headers(self):
        """Test CORS headers on all endpoints"""
        endpoints_and_methods = [
            ("/api/ingest", "POST", {"url": TEST_DOCUMENT_URL}),
            ("/api/chat", "POST", {"messages": [{"role": "user", "content": "test"}], "stream": False})
        ]
        
        cors_success = True
        
        for endpoint, method, payload in endpoints_and_methods:
            try:
                # Test actual request to check CORS headers
                if method == "POST":
                    response = self.session.post(f"{self.base_url}{endpoint}", json=payload)
                else:
                    response = self.session.get(f"{self.base_url}{endpoint}")
                
                # For regular requests, we mainly care about access-control-allow-origin
                origin_header = response.headers.get("access-control-allow-origin", "")
                if "*" not in origin_header:
                    self.log_test(f"CORS Headers - {endpoint}", False, 
                                f"CORS origin should allow *, got: {origin_header}")
                    cors_success = False
                else:
                    self.log_test(f"CORS Headers - {endpoint}", True, 
                                "CORS origin header present and correct")
                    
            except requests.exceptions.RequestException as e:
                self.log_test(f"CORS Headers - {endpoint}", False, 
                            f"Request failed: {str(e)}")
                cors_success = False
        
        # Test health endpoint CORS on localhost
        try:
            response = self.session.get("http://localhost:8001/health")
            origin_header = response.headers.get("access-control-allow-origin", "")
            if "*" not in origin_header:
                self.log_test("CORS Headers - /health", False, 
                            f"CORS origin should allow *, got: {origin_header}")
                cors_success = False
            else:
                self.log_test("CORS Headers - /health", True, 
                            "CORS origin header present and correct")
                    
        except requests.exceptions.RequestException as e:
            self.log_test("CORS Headers - /health", False, 
                        f"Request failed: {str(e)}")
            cors_success = False
        
        # Test preflight requests for POST endpoints
        preflight_endpoints = [
            "/api/ingest",
            "/api/chat"
        ]
        
        for endpoint in preflight_endpoints:
            try:
                # Test preflight OPTIONS request
                headers = {
                    "Origin": "https://example.com",
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "Content-Type"
                }
                response = requests.options(f"{self.base_url}{endpoint}", headers=headers, timeout=30)
                
                required_preflight_headers = [
                    "access-control-allow-origin",
                    "access-control-allow-methods"
                ]
                
                missing_headers = []
                for header in required_preflight_headers:
                    if header not in response.headers:
                        missing_headers.append(header)
                        
                if missing_headers:
                    self.log_test(f"CORS Preflight - {endpoint}", False, 
                                f"Missing preflight headers: {missing_headers}")
                    cors_success = False
                else:
                    self.log_test(f"CORS Preflight - {endpoint}", True, 
                                "Preflight CORS headers present")
                    
            except requests.exceptions.RequestException as e:
                self.log_test(f"CORS Preflight - {endpoint}", False, 
                            f"Preflight request failed: {str(e)}")
                cors_success = False
                
        return cors_success

    def run_all_tests(self):
        """Run all backend tests"""
        print("=" * 60)
        print("HAPLY CHATBOT MVP - BACKEND API TESTING")
        print("=" * 60)
        print(f"Testing backend at: {self.base_url}")
        print()
        
        # Run tests in order
        tests = [
            ("Health Endpoint", self.test_health_endpoint),
            ("Ingest Endpoint", self.test_ingest_endpoint), 
            ("Chat Endpoint", self.test_chat_endpoint),
            ("CORS Headers", self.test_cors_headers)
        ]
        
        passed = 0
        total = len(tests)
        
        for test_name, test_func in tests:
            print(f"Running {test_name} tests...")
            if test_func():
                passed += 1
            print("-" * 40)
            
        print()
        print("=" * 60)
        print("TEST SUMMARY")
        print("=" * 60)
        print(f"Passed: {passed}/{total}")
        
        # Print detailed results
        for result in self.test_results:
            status = "✅" if result["success"] else "❌"
            print(f"{status} {result['test']}: {result['details']}")
            
        print("=" * 60)
        
        return passed == total

if __name__ == "__main__":
    tester = BackendTester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)