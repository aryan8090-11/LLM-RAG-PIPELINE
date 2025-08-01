"""Test the improved question answering system"""

import requests
import json

BASE_URL = "http://localhost:8000"

def test_question_answering():
    print("🧪 Testing Improved Question Answering System")
    print("=" * 60)
    
    # First, let's upload a test document
    print("\n📤 Uploading test documents...")
    
    # Upload the sample documents
    test_files = [
        ("test_document.txt", "RAG Pipeline Documentation"),
        ("sample_python_guide.txt", "Python Programming Guide"),
        ("sample_ai_document.txt", "AI Overview Document"),
        ("sample_markdown.md", "Machine Learning Guide")
    ]
    
    uploaded_count = 0
    for filename, title in test_files:
        try:
            with open(filename, 'rb') as f:
                files = {'file': (filename, f, 'text/plain')}
                data = {'title': title}
                
                response = requests.post(f"{BASE_URL}/api/v1/documents/upload", 
                                       files=files, data=data)
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Uploaded: {filename}")
                uploaded_count += 1
            else:
                print(f"⚠️  Skipped: {filename} (might already exist)")
                
        except FileNotFoundError:
            print(f"⚠️  File not found: {filename}")
        except Exception as e:
            print(f"❌ Error uploading {filename}: {e}")
    
    print(f"\n📊 Successfully processed {uploaded_count} documents")
    
    # Test different types of questions
    test_questions = [
        # General questions
        ("What is a RAG pipeline?", "Should find RAG-specific information"),
        ("Tell me about Python", "Should find Python programming info"),
        ("What is machine learning?", "Should find ML information"),
        ("How does AI work?", "Should find AI-related content"),
        
        # Specific technical questions
        ("What programming languages are mentioned?", "Should extract language names"),
        ("What are the key features?", "Should find feature lists"),
        ("What libraries are discussed?", "Should find library information"),
        ("What applications are mentioned?", "Should find application examples"),
        
        # Different question formats
        ("List the types of machine learning", "Should find ML types"),
        ("Explain vector stores", "Should find vector store info"),
        ("What is natural language processing?", "Should find NLP information"),
        ("How do you use Python for data science?", "Should find data science info"),
    ]
    
    print("\n❓ Testing Different Question Types:")
    print("=" * 50)
    
    for i, (question, expected) in enumerate(test_questions, 1):
        print(f"\n{i:2d}. Q: {question}")
        print(f"    Expected: {expected}")
        
        try:
            response = requests.post(f"{BASE_URL}/api/v1/query", 
                                   json={"query": question, "max_results": 3})
            
            if response.status_code == 200:
                result = response.json()
                answer = result['response']
                sources = result.get('sources', [])
                
                print(f"    A: {answer[:150]}{'...' if len(answer) > 150 else ''}")
                print(f"    Sources: {len(sources)} documents")
                
                # Check if answer is different from generic template
                if "Based on the uploaded documents, here's what I found" in answer:
                    print("    ⚠️  Still using old template format")
                else:
                    print("    ✅ Using improved response format")
                    
            else:
                print(f"    ❌ Query failed: {response.status_code}")
                
        except Exception as e:
            print(f"    ❌ Error: {e}")
        
        print("-" * 50)
    
    print("\n🎯 Testing Resume-Style Questions:")
    print("=" * 40)
    
    # These are the types of questions you'd ask about a resume
    resume_questions = [
        "What is my name?",
        "What is my email address?",
        "What is my educational background?",
        "What companies have I worked for?",
        "What programming languages do I know?",
        "What are my technical skills?",
        "What projects have I worked on?",
        "What is my current job title?",
        "How many years of experience do I have?",
        "What certifications do I have?"
    ]
    
    for i, question in enumerate(resume_questions, 1):
        print(f"\n{i:2d}. Q: {question}")
        
        try:
            response = requests.post(f"{BASE_URL}/api/v1/query", 
                                   json={"query": question, "max_results": 5})
            
            if response.status_code == 200:
                result = response.json()
                answer = result['response']
                
                print(f"    A: {answer[:200]}{'...' if len(answer) > 200 else ''}")
                
                # Check response quality
                if "couldn't find" in answer.lower():
                    print("    📝 No specific info found - upload your resume!")
                elif len(answer) > 50:
                    print("    ✅ Detailed response provided")
                else:
                    print("    ⚠️  Short response")
                    
            else:
                print(f"    ❌ Query failed: {response.status_code}")
                
        except Exception as e:
            print(f"    ❌ Error: {e}")
    
    print("\n🎉 Testing Complete!")
    print("\n💡 Tips for Better Results:")
    print("- Upload your actual resume for personalized answers")
    print("- Ask specific questions about content in your documents")
    print("- Try different phrasings if you don't get good results")
    print("- The system now analyzes document content instead of giving generic responses")

if __name__ == "__main__":
    test_question_answering()