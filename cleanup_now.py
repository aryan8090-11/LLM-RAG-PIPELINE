"""Clean up duplicate documents using the new delete API"""

import requests
import json

BASE_URL = "http://localhost:8000"

def cleanup_duplicates():
    """Use the API to clean up duplicate documents"""
    print("🧹 Cleaning up duplicate documents...")
    
    try:
        # Call the cleanup endpoint
        response = requests.delete(f"{BASE_URL}/api/v1/documents/cleanup/duplicates")
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Cleanup successful!")
            print(f"📊 Deleted {result['deleted_count']} duplicate documents")
            
            if result['deleted_documents']:
                print("\n🗑️  Deleted documents:")
                for doc in result['deleted_documents']:
                    print(f"   - {doc['title']} (ID: {doc['id'][:8]}...)")
            
            return True
        else:
            print(f"❌ Cleanup failed: {response.status_code}")
            print(f"Error: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error during cleanup: {e}")
        return False

def list_documents():
    """List remaining documents after cleanup"""
    try:
        response = requests.get(f"{BASE_URL}/api/v1/documents")
        if response.status_code == 200:
            data = response.json()
            documents = data.get('documents', [])
            
            print(f"\n📄 Remaining documents: {len(documents)}")
            
            if documents:
                print("=" * 50)
                for i, doc in enumerate(documents, 1):
                    print(f"{i}. {doc.get('title', doc.get('filename', 'Unknown'))}")
                    print(f"   File: {doc.get('filename', 'Unknown')}")
                    print(f"   Content: {len(doc.get('content', '')):,} characters")
                    print()
            else:
                print("No documents found.")
                
        else:
            print(f"❌ Failed to list documents: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error listing documents: {e}")

def main():
    print("🧹 RAG Pipeline Document Cleanup")
    print("=" * 40)
    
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
    
    # Show current status
    try:
        response = requests.get(f"{BASE_URL}/api/v1/status")
        if response.status_code == 200:
            status = response.json()
            print(f"📊 Current documents: {status['documents_count']}")
        else:
            print("⚠️  Could not get current status")
    except:
        print("⚠️  Could not get current status")
    
    # Perform cleanup
    success = cleanup_duplicates()
    
    if success:
        # Show final status
        print("\n" + "="*40)
        list_documents()
        
        # Show final count
        try:
            response = requests.get(f"{BASE_URL}/api/v1/status")
            if response.status_code == 200:
                status = response.json()
                print(f"🎉 Final document count: {status['documents_count']}")
        except:
            pass
    
    print("\n✅ Cleanup completed!")

if __name__ == "__main__":
    main()