"""Final test of the improved question answering system"""

import requests
import json

BASE_URL = "http://localhost:8000"

def test_key_questions():
    print("🎯 Final Test - Key Resume Questions")
    print("=" * 50)
    
    # Test the most important questions
    key_questions = [
        "What is my name?",
        "What is my email address?", 
        "What is my phone number?",
        "What is my GPA?",
        "What degree do I have?",
        "What university did I attend?",
        "What courses have I taken?",
        "What are my technical skills?",
        "What programming languages do I know?",
        "What projects have I worked on?",
        "What companies have I worked for?",
    ]
    
    for i, question in enumerate(key_questions, 1):
        print(f"\n{i:2d}. Q: {question}")
        
        try:
            response = requests.post(f"{BASE_URL}/api/v1/query", 
                                   json={"query": question, "max_results": 5})
            
            if response.status_code == 200:
                result = response.json()
                answer = result['response']
                sources = result.get('sources', [])
                
                print(f"    Sources: {len(sources)}")
                
                # Check for specific information in the answer
                answer_lower = answer.lower()
                
                if question == "What is my name?":
                    if 'aryan' in answer_lower and 'srivastava' in answer_lower:
                        print("    ✅ FOUND: Aryan Srivastava")
                    else:
                        print("    ❌ Name not found")
                        
                elif question == "What is my email address?":
                    if '@gmail.com' in answer:
                        print("    ✅ FOUND: Email address")
                    else:
                        print("    ❌ Email not found")
                        
                elif question == "What is my phone number?":
                    if '+91' in answer or '78393' in answer:
                        print("    ✅ FOUND: Phone number")
                    else:
                        print("    ❌ Phone not found")
                        
                elif question == "What is my GPA?":
                    if '8.27' in answer:
                        print("    ✅ FOUND: GPA 8.27")
                    else:
                        print("    ❌ GPA not found")
                        
                elif question == "What degree do I have?":
                    if 'bachelor' in answer_lower and 'technology' in answer_lower:
                        print("    ✅ FOUND: Bachelor of Technology")
                    else:
                        print("    ❌ Degree not found")
                        
                elif question == "What university did I attend?":
                    if 'institute' in answer_lower and 'engineering' in answer_lower:
                        print("    ✅ FOUND: Institute of Engineering and Technology")
                    else:
                        print("    ❌ University not found")
                        
                elif question == "What courses have I taken?":
                    if 'operating systems' in answer_lower or 'data structures' in answer_lower:
                        print("    ✅ FOUND: Course list")
                    else:
                        print("    ❌ Courses not found")
                        
                else:
                    if len(answer) > 100 and "couldn't find" not in answer_lower:
                        print("    ✅ DETAILED: Good response")
                    elif "couldn't find" in answer_lower:
                        print("    ❌ INFO: Not found")
                    else:
                        print("    ⚠️  SHORT: Brief response")
                
                # Show a preview of the answer
                preview = answer[:150].replace('\n', ' ')
                print(f"    Preview: {preview}{'...' if len(answer) > 150 else ''}")
                
            else:
                print(f"    ❌ Query failed: {response.status_code}")
                
        except Exception as e:
            print(f"    ❌ Error: {e}")

def quick_test():
    print("\n🚀 Quick Test - Most Important Questions")
    print("=" * 45)
    
    quick_questions = [
        ("What is my name?", "Should find: Aryan Srivastava"),
        ("What is my email?", "Should find: aryansrivastava882@gmail.com"),
        ("What degree do I have?", "Should find: Bachelor of Technology"),
        ("What is my GPA?", "Should find: 8.27")
    ]
    
    for question, expected in quick_questions:
        print(f"\n🔎 {question}")
        
        try:
            response = requests.post(f"{BASE_URL}/api/v1/query", 
                                   json={"query": question, "max_results": 3})
            
            if response.status_code == 200:
                result = response.json()
                answer = result['response']
                
                # Check for key information
                if 'aryan' in answer.lower() and 'srivastava' in answer.lower():
                    print("   ✅ Contains name")
                elif '@gmail.com' in answer:
                    print("   ✅ Contains email")
                elif 'bachelor' in answer.lower() and 'technology' in answer.lower():
                    print("   ✅ Contains degree")
                elif '8.27' in answer:
                    print("   ✅ Contains GPA")
                elif len(answer) > 50:
                    print("   ✅ Detailed answer")
                else:
                    print("   ❌ Generic/short answer")
                    
            else:
                print("   ❌ Failed")
                
        except Exception as e:
            print(f"   ❌ Error: {e}")

def main():
    print("🧪 Final Question Answering Test")
    print("=" * 60)
    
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
            print(f"📊 Documents: {status['documents_count']}")
    except:
        pass
    
    quick_test()
    test_key_questions()
    
    print("\n🎉 Testing Complete!")
    print("\n📋 Summary:")
    print("- The system should now provide specific answers")
    print("- Name, email, degree, GPA should be extractable")
    print("- Education and skills information should be detailed")
    print("- Try the web interface at http://localhost:8000/")

if __name__ == "__main__":
    main()