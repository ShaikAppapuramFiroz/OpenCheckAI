"""
Test script for backend API endpoints
"""

import requests
import os

API_URL = "http://localhost:8000"

def test_health():
    """Test health endpoint"""
    print("Testing /health endpoint...")
    response = requests.get(f"{API_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    print()

def test_analyze():
    """Test analyze endpoint with a sample file"""
    print("Testing /analyze endpoint...")
    
    # Create a test file
    test_content = """
    Machine learning is a subset of artificial intelligence that enables computers 
    to learn from data. Deep learning uses neural networks with multiple layers to 
    process complex patterns. These technologies have revolutionized various fields 
    including computer vision, natural language processing, and robotics.
    """
    
    test_file = "test_document.txt"
    with open(test_file, 'w') as f:
        f.write(test_content)
    
    try:
        with open(test_file, 'rb') as f:
            files = {'file': (test_file, f, 'text/plain')}
            data = {
                'student_name': 'Test Student',
                'include_ai_check': True,
                'include_plagiarism_check': True
            }
            
            response = requests.post(f"{API_URL}/analyze", files=files, data=data)
            print(f"Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"Report ID: {result['report_id']}")
                print(f"Word Count: {result['word_count']}")
                
                if 'ai_detection' in result:
                    ai = result['ai_detection']
                    print(f"AI Probability: {ai['overall_ai_probability']}%")
                    print(f"Verdict: {ai['verdict']}")
                
                if 'plagiarism_detection' in result:
                    plag = result['plagiarism_detection']
                    print(f"Plagiarism: {plag['overall_plagiarism_percentage']}%")
                    print(f"Sources Found: {plag['sources_found']}")
            else:
                print(f"Error: {response.text}")
    
    finally:
        # Clean up
        if os.path.exists(test_file):
            os.remove(test_file)
    
    print()

def test_endpoints():
    print("=" * 60)
    print("Testing OpenCheckAI Backend API")
    print("=" * 60)
    print()
    
    try:
        test_health()
        test_analyze()
        
        print("=" * 60)
        print("Backend tests complete!")
        print("=" * 60)
    
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to backend")
        print("Make sure the backend server is running on http://localhost:8000")
        print("Run: python scripts/start_backend.py")

if __name__ == "__main__":
    test_endpoints()
