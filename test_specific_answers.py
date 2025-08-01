"""Test the improved specific answer system"""

import requests
import json

BASE_URL = "http://localhost:8000"

def test_specific_questions():
    print("🎯 Testing Specific Answer Generation")
    print("=" * 50)
    
    # Test questions that should now give specific answers
    test_questions = [
        ("What is my name?", "Should extract: Aryan Srivastava"),
        ("What is my email address?", "Should extract: aryansrivastava882@gmail.com"),
        ("What is my phone number?", "Should extract: +91-78393-27897"),
        ("What is my educational background?", "Should find degree and university info"),
        ("What degree do I have?", "Should find: Bachelor of Technology"),
        ("What university did I attend?", "Should find: Institute of Engineering and Technology"),
        ("What is my GPA?", "Should find: 8.27"),
        ("What programming languages do I know?", "Should find technical skills"),
        ("What are my technical skills?", "Should find skills section"),
        ("What projects have I worked on?", "Should find project information"),
        ("What companies have I worked for?", "Should find work experience"),
        ("What courses have I taken?", "Should find course list"),
    ]
    
    print("Testing resume-specific questions:")
    print("-" * 40)
    
    for i, (question, expected) in enumerate(test_questions, 1):
        print(f"\n{i:2d}. Q: {question}")
        print(f"    Expected: {expected}")
        
        try:
            response = requests.post(f"{BASE_URL}/api/v1/query", 
                                   json={"query": question, "max_results": 5})
            
            if response.status_code == 200:
                result = response.json()
                answer = result['response']
                sources = result.get('sources', [])
                
                print(f"    Sources found: {len(sources)}")
                print(f"    Answer:")
                print(f"    {'-' * 30}")
                
                # Print full answer, but limit to reasonable length for display
                if len(answer) > 300:
                    print(f"    {answer[:300]}...")
                    print(f"    [Answer continues... Total length: {len(answer)} chars]")
                else:
                    print(f"    {answer}")
                
                print(f"    {'-' * 30}")
                
                # Check if answer contains specific information
                answer_lower = answer.lower()
                if 'aryan' in answer_lower and 'srivastava' in answer_lower:
                    print("    ✅ Contains name information")
                elif '@gmail.com' in answer:
                    print("    ✅ Contains email information")
                elif 'bachelor' in answer_lower or 'technology' in answer_lower:
                    print("    ✅ Contains education information")
                elif 'gpa' in answer_lower or '8.27' in answer:
                    print("    ✅ Contains GPA information")
                elif len(answer) > 100 and "couldn't find" not in answer_lower:
                    print("    ✅ Detailed response provided")
                elif "couldn't find" in answer_lower:
                    print("    ⚠️  Information not found")
                else:
                    print("    ⚠️  Generic or short response")
                    
            else:
                print(f"    ❌ Query failed: {response.status_code}")
                
        except Exception as e:
            print(f"    ❌ Error: {e}")
        
        print()

def test_search_improvements():
    print("\n🔍 Testing Search Improvements")
    print("=" * 40)
    
    # Test searches that should now work better
    search_terms = [
        "university",
        "degree", 
        "bachelor",
        "institute",
        "technology",
        "engineering",
        "GPA",
        "courses",
        "skills",
        "programming"
    ]
    
    for term in search_terms:
        print(f"\n🔎 Searching for: '{term}'")
        
        try:
            response = requests.post(f"{BASE_URL}/api/v1/query", 
                                   json={"query": term, "max_results": 3})
            
            if response.status_code == 200:
                result = response.json()
                sources = result.get('sources', [])
                answer = result['response']
                
                if sources:
                    print(f"   ✅ Found {len(sources)} sources")
                    print(f"   Answer preview: {answer[:100]}...")
                else:
                    print(f"   ❌ No sources found")
                    
            else:
                print(f"   ❌ Search failed: {response.status_code}")
                
        except Exception as e:
            print(f"   ❌ Error: {e}")

def main():
    print("🧪 Testing Improved Question Answering")
    print("=" * 60)
    
    # Check if server is running
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code != 200:
            print("❌ Server is not running. Please start the server first.")
            return
    except:
        print("❌ Cannot connect to server. Please start the server first.")
        return
    
    print("✅ Server is running")
    
    # Show current document count
    try:
        response = requests.get(f"{BASE_URL}/api/v1/status")
        if response.status_code == 200:
            status = response.json()
            print(f"📊 Documents loaded: {status['documents_count']}")
        else:
            print("⚠️  Could not get status")
    except:
        print("⚠️  Could not get status")
    
    test_specific_questions()
    test_search_improvements()
    
    print("\n🎉 Testing Complete!")
    print("\n💡 Key Improvements:")
    print("- Enhanced search with synonyms and better keyword matching")
    print("- Section-aware parsing (Education, Skills, Experience)")
    print("- Full content analysis (not truncated to 500 chars)")
    print("- Specific response generation for different question types")
    print("- Better extraction of structured information")

if __name__ == "__main__":
    main()