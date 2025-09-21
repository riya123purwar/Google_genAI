import requests
import sys
import json
import time
from datetime import datetime
import os

class InvestmentMemoAPITester:
    def __init__(self, base_url="https://investsight-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.test_memo_id = None

    def run_test(self, name, method, endpoint, expected_status, data=None, files=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}" if not endpoint.startswith('http') else endpoint
        headers = {'Content-Type': 'application/json'} if not files else {}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=30)
            elif method == 'POST':
                if files:
                    response = requests.post(url, data=data, files=files, timeout=30)
                else:
                    response = requests.post(url, json=data, headers=headers, timeout=30)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2)[:200]}...")
                    return True, response_data
                except:
                    print(f"   Response: {response.text[:200]}...")
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"   Response: {response.text[:200]}...")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test root API endpoint"""
        return self.run_test("Root API Endpoint", "GET", "", 200)

    def test_stats_endpoint(self):
        """Test stats endpoint"""
        success, response = self.run_test("Stats Endpoint", "GET", "stats", 200)
        if success:
            required_fields = ['total_analyses', 'active_analyses', 'interviews_completed', 'ai_agents_active']
            for field in required_fields:
                if field not in response:
                    print(f"❌ Missing required field: {field}")
                    return False
            print("✅ All required stats fields present")
        return success

    def test_sector_benchmarks(self):
        """Test sector benchmarks endpoints"""
        # Test all benchmarks
        success1, response1 = self.run_test("All Sector Benchmarks", "GET", "sector-benchmarks", 200)
        
        # Test specific sector benchmark
        success2, response2 = self.run_test("FinTech Benchmark", "GET", "sector-benchmarks/fintech", 200)
        
        return success1 and success2

    def test_document_upload(self):
        """Test document upload functionality"""
        # Create a test file
        test_content = """
        STARTUP PITCH DECK
        
        Company: TestStartup AI
        Founder: John Doe
        
        Problem: Current investment analysis is manual and time-consuming
        Solution: AI-powered investment memo generation platform
        Market Size: $50B investment management market
        Traction: 100 beta users, $10K MRR
        Team: 5 engineers, 2 business development
        Funding: Seeking $2M Series A
        """
        
        # Create temporary file
        with open('/tmp/test_pitch.txt', 'w') as f:
            f.write(test_content)
        
        # Test upload
        with open('/tmp/test_pitch.txt', 'rb') as f:
            files = {'file': ('test_pitch.txt', f, 'text/plain')}
            data = {
                'startup_name': 'TestStartup AI',
                'founder_name': 'John Doe',
                'sector': 'ai'
            }
            
            success, response = self.run_test(
                "Document Upload", 
                "POST", 
                "upload-document", 
                200, 
                data=data, 
                files=files
            )
            
            if success and 'id' in response:
                self.test_memo_id = response['id']
                print(f"✅ Document uploaded successfully, memo ID: {self.test_memo_id}")
                
                # Wait a bit for background processing
                print("⏳ Waiting for background analysis...")
                time.sleep(5)
                
                return True
            
        return False

    def test_get_memos(self):
        """Test getting all memos"""
        success, response = self.run_test("Get All Memos", "GET", "memos", 200)
        if success and isinstance(response, list):
            print(f"✅ Found {len(response)} memos")
            return True
        return success

    def test_get_specific_memo(self):
        """Test getting specific memo"""
        if not self.test_memo_id:
            print("⚠️  Skipping specific memo test - no memo ID available")
            return True
            
        success, response = self.run_test(
            "Get Specific Memo", 
            "GET", 
            f"memos/{self.test_memo_id}", 
            200
        )
        
        if success:
            print(f"✅ Retrieved memo for: {response.get('startup_name', 'Unknown')}")
            print(f"   Status: {response.get('status', 'Unknown')}")
            print(f"   Sector: {response.get('sector', 'Unknown')}")
        
        return success

    def test_ai_integration(self):
        """Test if AI integration is working by checking environment"""
        print("\n🤖 Testing AI Integration Setup...")
        
        # Check if EMERGENT_LLM_KEY is configured
        try:
            with open('/app/backend/.env', 'r') as f:
                env_content = f.read()
                if 'EMERGENT_LLM_KEY' in env_content:
                    print("✅ EMERGENT_LLM_KEY found in environment")
                    return True
                else:
                    print("❌ EMERGENT_LLM_KEY not found in environment")
                    return False
        except Exception as e:
            print(f"❌ Error checking environment: {str(e)}")
            return False

def main():
    print("🚀 Starting Investment Memo AI Platform Backend Tests")
    print("=" * 60)
    
    tester = InvestmentMemoAPITester()
    
    # Run all tests
    tests = [
        tester.test_root_endpoint,
        tester.test_stats_endpoint,
        tester.test_sector_benchmarks,
        tester.test_get_memos,
        tester.test_document_upload,
        tester.test_get_specific_memo,
        tester.test_ai_integration
    ]
    
    for test in tests:
        try:
            test()
        except Exception as e:
            print(f"❌ Test failed with exception: {str(e)}")
    
    # Print final results
    print("\n" + "=" * 60)
    print(f"📊 BACKEND TEST RESULTS")
    print(f"Tests Run: {tester.tests_run}")
    print(f"Tests Passed: {tester.tests_passed}")
    print(f"Success Rate: {(tester.tests_passed/tester.tests_run*100):.1f}%" if tester.tests_run > 0 else "0%")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All backend tests passed!")
        return 0
    else:
        print("⚠️  Some backend tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())