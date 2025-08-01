"""Test script to upload documents and query them"""

import requests
import json
from pathlib import Path

BASE_URL = "http://localhost:8000"

def test_upload_and_query():
    print("🧪 Testing Enhanced RAG Pipeline")
    print("=" * 50)
    
    # Test files to upload
    test_files = [
        "test_document.txt",
        "sample_python_guide.txt", 
        "sample_ai_document.txt",
        "sample_markdown.md"
    ]
    
    uploaded_docs = []
    
    # Upload documents
    print("\n📤 Uploading documents...")
    for filename in test_files:
        filepath = Path(filename)
        if filepath.exists():
            try:
                with open(filepath, 'rb') as f:
                    files = {'file': (filename, f, 'text/plain')}
                    data = {'title': f"Test: {filename}"}
                    
                    response = requests.post(f"{BASE_URL}/api/v1/documents/upload", 
                                           files=files, data=data)
                    
                if response.status_code == 200:
                    result = response.json()
                    print(f"✅ Uploaded: {filename} (ID: {result['id']})")
                    uploaded_docs.append(result)
                else:
                    print(f"❌ Failed to upload {filename}: {response.text}")
                    
            except Exception as e:
                print(f"❌ Error uploading {filename}: {e}")
        else:
            print(f"⚠️  File not found: {filename}")
    
    print(f"\n📊 Successfully uploaded {len(uploaded_docs)} documents")
    
    # Test queries
    test_queries = [
        "What is a RAG pipeline?",
        "Tell me about Python programming",
        "What are the types of machine learning?",
        "How is AI used in healthcare?",
        "What are Python libraries for data science?"
    ]
    
    print("\n❓ Testing queries...")
    for i, query in enumerate(test_queries, 1):
        try:
            response = requests.post(f"{BASE_URL}/api/v1/query", 
                                   json={"query": query, "max_results": 3})
            
            if response.status_code == 200:
                result = response.json()
                print(f"\n{i}. Q: {query}")
                print(f"   A: {result['response'][:200]}...")
                print(f"   Sources: {len(result['sources'])} documents")
            else:
                print(f"❌ Query failed: {response.text}")
                
        except Exception as e:
            print(f"❌ Error with query '{query}': {e}")
    
    # Check system status
    print("\n📊 System Status:")
    try:
        response = requests.get(f"{BASE_URL}/api/v1/status")
        if response.status_code == 200:
            status = response.json()
            print(f"   Documents: {status['documents_count']}")
            print(f"   Supported formats: {list(status['supported_formats'].keys())}")
            print(f"   PDF support: {status['supported_formats']['pdf']}")
            print(f"   DOCX support: {status['supported_formats']['docx']}")
        else:
            print(f"❌ Status check failed: {response.text}")
    except Exception as e:
        print(f"❌ Error checking status: {e}")
    
    print("\n🎉 Test completed!")

if __name__ == "__main__":
    test_upload_and_query()