"""Debug script to see what's actually in the documents"""

import requests
import json

BASE_URL = "http://localhost:8000"

def debug_documents():
    print("🔍 Debugging Document Content")
    print("=" * 50)
    
    # Get all documents
    try:
        response = requests.get(f"{BASE_URL}/api/v1/documents")
        if response.status_code == 200:
            data = response.json()
            documents = data.get('documents', [])
            
            print(f"📊 Found {len(documents)} documents")
            
            for i, doc in enumerate(documents, 1):
                print(f"\n📄 Document {i}: {doc.get('title', doc.get('filename', 'Unknown'))}")
                print(f"   ID: {doc['id']}")
                print(f"   Filename: {doc.get('filename', 'Unknown')}")
                print(f"   Content Length: {len(doc.get('content', ''))}")
                
                # Show first 500 characters
                content = doc.get('content', '')
                print(f"   First 500 chars:")
                print(f"   {'-' * 40}")
                print(f"   {content[:500]}")
                print(f"   {'-' * 40}")
                
                # Show lines that might contain key information
                lines = content.split('\n')
                print(f"   Total lines: {len(lines)}")
                
                # Look for key patterns
                key_patterns = ['name', 'email', '@', 'education', 'degree', 'university', 'experience', 'skill', 'project']
                relevant_lines = []
                
                for line_num, line in enumerate(lines):
                    line_lower = line.lower()
                    if any(pattern in line_lower for pattern in key_patterns):
                        relevant_lines.append((line_num + 1, line.strip()))
                
                if relevant_lines:
                    print(f"   Key information lines:")
                    for line_num, line in relevant_lines[:10]:  # Show first 10 relevant lines
                        print(f"   Line {line_num}: {line}")
                else:
                    print(f"   No key information patterns found")
                
                print("\n" + "="*60)
        else:
            print(f"❌ Failed to get documents: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

def test_search_function():
    print("\n🔍 Testing Search Function")
    print("=" * 30)
    
    test_queries = [
        "name",
        "email", 
        "education",
        "Aryan",
        "university",
        "degree",
        "programming",
        "python"
    ]
    
    for query in test_queries:
        print(f"\n🔎 Searching for: '{query}'")
        
        try:
            response = requests.post(f"{BASE_URL}/api/v1/query", 
                                   json={"query": query, "max_results": 3})
            
            if response.status_code == 200:
                result = response.json()
                sources = result.get('sources', [])
                
                print(f"   Found {len(sources)} sources")
                for i, source in enumerate(sources, 1):
                    print(f"   Source {i}: Score {source.get('score', 0)}")
                    print(f"   Content preview: {source.get('content', '')[:100]}...")
                    
                print(f"   Response: {result['response'][:200]}...")
            else:
                print(f"   ❌ Search failed: {response.status_code}")
                
        except Exception as e:
            print(f"   ❌ Error: {e}")

def main():
    debug_documents()
    test_search_function()

if __name__ == "__main__":
    main()