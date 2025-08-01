"""Delete documents using the API while server is running"""

import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"

def list_documents():
    """List all documents via API"""
    try:
        response = requests.get(f"{BASE_URL}/api/v1/documents")
        if response.status_code == 200:
            data = response.json()
            documents = data.get('documents', [])
            
            print("📄 Current Documents:")
            print("=" * 60)
            
            if not documents:
                print("No documents found.")
                return []
            
            for i, doc in enumerate(documents, 1):
                print(f"{i:2d}. {doc.get('title', doc.get('filename', 'Unknown'))}")
                print(f"    ID: {doc['id']}")
                print(f"    File: {doc.get('filename', 'Unknown')}")
                print(f"    Content: {len(doc.get('content', '')):,} characters")
                print(f"    Uploaded: {doc.get('created_at', 'Unknown')}")
                print()
            
            return documents
        else:
            print(f"❌ Failed to get documents: {response.status_code}")
            return []
    except Exception as e:
        print(f"❌ Error getting documents: {e}")
        return []

def add_delete_endpoint():
    """Add a delete endpoint to the running server"""
    print("🔧 Adding delete functionality to the server...")
    
    # We need to add this to the running server
    # Let's create a simple delete function that we can call
    delete_code = '''
# Add this to your run_simple.py file after the other endpoints:

@app.delete("/api/v1/documents/{document_id}")
async def delete_document(document_id: str):
    try:
        # Remove from memory
        if document_id in documents:
            doc_title = documents[document_id].get('title', documents[document_id].get('filename', 'Unknown'))
            del documents[document_id]
            
            # Remove from database
            conn = sqlite3.connect('ragdb.db')
            cursor = conn.cursor()
            cursor.execute('DELETE FROM documents WHERE id = ?', (document_id,))
            conn.commit()
            conn.close()
            
            return {
                "message": f"Document deleted successfully",
                "id": document_id,
                "title": doc_title
            }
        else:
            raise HTTPException(status_code=404, detail="Document not found")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Delete failed: {str(e)}")
'''
    
    print("To enable document deletion, you need to:")
    print("1. Stop the server (Ctrl+C)")
    print("2. Add the delete endpoint to run_simple.py")
    print("3. Restart the server")
    print("\nOr use the manual cleanup method below...")

def manual_cleanup():
    """Manual cleanup by showing document IDs for deletion"""
    documents = list_documents()
    
    if not documents:
        return
    
    print("\n🧹 Manual Document Cleanup")
    print("=" * 30)
    
    # Group by filename to find duplicates
    filename_groups = {}
    for doc in documents:
        filename = doc.get('filename', 'unknown')
        if filename not in filename_groups:
            filename_groups[filename] = []
        filename_groups[filename].append(doc)
    
    # Show duplicates
    duplicates_found = False
    for filename, docs in filename_groups.items():
        if len(docs) > 1:
            duplicates_found = True
            print(f"\n📄 {filename} has {len(docs)} copies:")
            
            # Sort by creation date (newest first)
            docs.sort(key=lambda x: x.get('created_at', ''), reverse=True)
            
            for i, doc in enumerate(docs):
                status = "✅ KEEP (newest)" if i == 0 else "🗑️  DELETE (duplicate)"
                print(f"   {status}")
                print(f"   ID: {doc['id']}")
                print(f"   Uploaded: {doc.get('created_at', 'Unknown')}")
                print()
    
    if not duplicates_found:
        print("✅ No duplicate documents found!")
    else:
        print("\n📝 To delete duplicates manually:")
        print("1. Note the IDs of documents marked for deletion")
        print("2. Stop the server")
        print("3. Run the database cleanup script")
        print("4. Restart the server")

def create_delete_endpoint_patch():
    """Create a patch file to add delete functionality"""
    
    patch_content = '''
# Add this code to your run_simple.py file, after the other API endpoints:

@app.delete("/api/v1/documents/{document_id}")
async def delete_document(document_id: str):
    """Delete a document by ID"""
    try:
        # Remove from memory
        if document_id in documents:
            doc_info = documents[document_id]
            doc_title = doc_info.get('title', doc_info.get('filename', 'Unknown'))
            del documents[document_id]
            
            # Remove from database
            conn = sqlite3.connect('ragdb.db')
            cursor = conn.cursor()
            cursor.execute('DELETE FROM documents WHERE id = ?', (document_id,))
            deleted_rows = cursor.rowcount
            conn.commit()
            conn.close()
            
            if deleted_rows > 0:
                return {
                    "message": "Document deleted successfully",
                    "id": document_id,
                    "title": doc_title
                }
            else:
                raise HTTPException(status_code=404, detail="Document not found in database")
                
        else:
            raise HTTPException(status_code=404, detail="Document not found")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Delete failed: {str(e)}")

@app.delete("/api/v1/documents/cleanup/duplicates")
async def cleanup_duplicates():
    """Remove duplicate documents (keep newest of each filename)"""
    try:
        # Group documents by filename
        filename_groups = {}
        for doc_id, doc_info in documents.items():
            filename = doc_info.get('filename', 'unknown')
            if filename not in filename_groups:
                filename_groups[filename] = []
            filename_groups[filename].append((doc_id, doc_info))
        
        deleted_count = 0
        deleted_docs = []
        
        # Process each group
        for filename, docs in filename_groups.items():
            if len(docs) > 1:
                # Sort by creation date (newest first)
                docs.sort(key=lambda x: x[1].get('created_at', ''), reverse=True)
                
                # Keep first (newest), delete rest
                for i, (doc_id, doc_info) in enumerate(docs):
                    if i > 0:  # Skip the first (newest) one
                        # Remove from memory
                        if doc_id in documents:
                            del documents[doc_id]
                        
                        # Remove from database
                        conn = sqlite3.connect('ragdb.db')
                        cursor = conn.cursor()
                        cursor.execute('DELETE FROM documents WHERE id = ?', (doc_id,))
                        conn.commit()
                        conn.close()
                        
                        deleted_count += 1
                        deleted_docs.append({
                            'id': doc_id,
                            'title': doc_info.get('title', filename),
                            'filename': filename
                        })
        
        return {
            "message": f"Cleanup completed. Deleted {deleted_count} duplicate documents.",
            "deleted_count": deleted_count,
            "deleted_documents": deleted_docs
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Cleanup failed: {str(e)}")
'''
    
    with open('delete_endpoints_patch.py', 'w') as f:
        f.write(patch_content)
    
    print("✅ Created delete_endpoints_patch.py")
    print("\nTo add delete functionality:")
    print("1. Copy the code from delete_endpoints_patch.py")
    print("2. Add it to your run_simple.py file")
    print("3. Restart the server")
    print("4. You'll then have DELETE endpoints available!")

def main():
    print("🧹 Document Cleanup Tool (API Version)")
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
    
    # List current documents
    documents = list_documents()
    
    if not documents:
        print("✅ No documents to clean up!")
        return
    
    print(f"\n📊 Found {len(documents)} documents total")
    
    # Show manual cleanup options
    manual_cleanup()
    
    # Create patch file for delete functionality
    print("\n" + "="*50)
    create_delete_endpoint_patch()

if __name__ == "__main__":
    main()