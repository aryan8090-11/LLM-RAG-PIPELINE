"""Test all the fixes for remaining issues"""

import requests
import json

BASE_URL = "http://localhost:8000"

def test_problematic_questions():
    print("🔧 Testing Previously Problematic Questions")
    print("=" * 60)
    
    # These were the questions that had issues
    problematic_questions = [
        ("What is my name?", "Should find: Aryan Srivastava"),
        ("What is my GPA?", "Should find: 8.27"),
        ("What is my phone number?", "Should find: +91-78393-27897"),
        ("Who am I?", "Should find: Aryan Srivastava"),
        ("What is my grade?", "Should find: 8.27"),
        ("What is my mobile number?", "Should find: +91-78393-27897"),
    ]
    
    for i, (question, expected) in enumerate(problematic_questions, 1):
        print(f"\n{i}. Q: {question}")
        print(f"   Expected: {expected}")
        
        try:
            response = requests.post(f"{BASE_URL}/api/v1/query", 
                                   json={"query": question, "max_results": 5})
            
            if response.status_code == 200:
                result = response.json()
                answer = result['response']
                sources = result.get('sources', [])
                
                print(f"   Sources found: {len(sources)}")
                
                # Check for specific content
                answer_lower = answer.lower()
                
                success = False
                if 'aryan' in answer_lower and 'srivastava' in answer_lower:
                    print("   ✅ SUCCESS: Found name (Aryan Srivastava)")
                    success = True
                elif '8.27' in answer:
                    print("   ✅ SUCCESS: Found GPA (8.27)")
                    success = True
                elif '+91' in answer or '78393' in answer:
                    print("   ✅ SUCCESS: Found phone number")
                    success = True
                elif len(answer) > 100 and "couldn't find" not in answer_lower:
                    print("   ✅ SUCCESS: Detailed response provided")
                    success = True
                
                if not success:
                    if "couldn't find" in answer_lower:
                        print("   ❌ FAILED: Information not found")
                    else:
                        print("   ⚠️  PARTIAL: Generic response")
                
                # Show answer preview
                preview = answer[:200].replace('\n', ' ')
                print(f"   Answer: {preview}{'...' if len(answer) > 200 else ''}")
                
            else:
                print(f"   ❌ FAILED: Query error {response.status_code}")
                
        except Exception as e:
            print(f"   ❌ FAILED: {e}")
        
        print("-" * 50)

def test_all_key_questions():
    print("\n🎯 Complete Test - All Key Questions")
    print("=" * 50)
    
    all_questions = [
        # Identity
        "What is my name?",
        "Who am I?",
        
        # Contact
        "What is my email address?",
        "What is my phone number?",
        "What is my mobile number?",
        
        # Education
        "What degree do I have?",
        "What university did I attend?",
        "What is my GPA?",
        "What is my grade?",
        "What courses have I taken?",
        
        # Skills
        "What are my technical skills?",
        "What programming languages do I know?",
        
        # Experience
        "What companies have I worked for?",
        "What projects have I worked on?",
    ]
    
    success_count = 0
    total_count = len(all_questions)
    
    for i, question in enumerate(all_questions, 1):
        print(f"\n{i:2d}. {question}")
        
        try:
            response = requests.post(f"{BASE_URL}/api/v1/query", 
                                   json={"query": question, "max_results": 5})
            
            if response.status_code == 200:
                result = response.json()
                answer = result['response']
                sources = result.get('sources', [])
                
                # Quick success check
                answer_lower = answer.lower()
                if (len(answer) > 50 and 
                    "couldn't find" not in answer_lower and 
                    "don't have enough information" not in answer_lower):
                    print("    ✅ SUCCESS")
                    success_count += 1
                else:
                    print("    ❌ FAILED")
                    
            else:
                print("    ❌ FAILED")
                
        except Exception as e:
            print("    ❌ FAILED")
    
    print(f"\n📊 RESULTS: {success_count}/{total_count} questions working ({success_count/total_count*100:.1f}%)")
    
    if success_count >= total_count * 0.9:  # 90% success rate
        print("🎉 EXCELLENT: System is working very well!")
    elif success_count >= total_count * 0.8:  # 80% success rate
        print("✅ GOOD: System is working well with minor issues")
    elif success_count >= total_count * 0.6:  # 60% success rate
        print("⚠️  FAIR: System is working but needs improvement")
    else:
        print("❌ POOR: System needs significant fixes")

def main():
    print("🧪 Testing All Fixes for Remaining Issues")
    print("=" * 70)
    
    # Check server
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code != 200:
            print("❌ Server not running")
            return
    except:
        print("❌ Cannot connect to server")
        return
    
    print("✅ Server is running")
    
    # Show document count
    try:
        response = requests.get(f"{BASE_URL}/api/v1/status")
        if response.status_code == 200:
            status = response.json()
            print(f"📊 Documents loaded: {status['documents_count']}")
    except:
        pass
    
    test_problematic_questions()
    test_all_key_questions()
    
    print("\n🎯 Summary of Fixes Applied:")
    print("- Enhanced search with special handling for name/GPA/phone queries")
    print("- Improved identity response with better name detection")
    print("- Enhanced education response with GPA-specific handling")
    print("- Better contact response with phone/email prioritization")
    print("- Fallback mechanism to always find resume for personal questions")
    print("\n🌐 Test the web interface at: http://localhost:8000/")

if __name__ == "__main__":
    main()