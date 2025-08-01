"""Clean up old and duplicate documents from the RAG pipeline"""

import sqlite3
import os
from datetime import datetime

def list_documents():
    """List all documents in the database"""
    conn = sqlite3.connect('ragdb.db')
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, title, filename, LENGTH(content) as content_length, created_at 
        FROM documents 
        ORDER BY created_at DESC
    """)
    
    documents = cursor.fetchall()
    conn.close()
    
    print("📄 Current Documents in Database:")
    print("=" * 80)
    
    for i, (doc_id, title, filename, content_length, created_at) in enumerate(documents, 1):
        print(f"{i:2d}. {title or filename}")
        print(f"    ID: {doc_id}")
        print(f"    File: {filename}")
        print(f"    Size: {content_length:,} characters")
        print(f"    Uploaded: {created_at}")
        print()
    
    return documents

def delete_document(doc_id):
    """Delete a specific document by ID"""
    conn = sqlite3.connect('ragdb.db')
    cursor = conn.cursor()
    
    # First check if document exists
    cursor.execute("SELECT title, filename FROM documents WHERE id = ?", (doc_id,))
    doc = cursor.fetchone()
    
    if not doc:
        print(f"❌ Document with ID {doc_id} not found!")
        conn.close()
        return False
    
    # Delete the document
    cursor.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    conn.commit()
    
    if cursor.rowcount > 0:
        print(f"✅ Deleted: {doc[0] or doc[1]} (ID: {doc_id[:8]}...)")
        conn.close()
        return True
    else:
        print(f"❌ Failed to delete document with ID {doc_id}")
        conn.close()
        return False

def delete_duplicates():
    """Delete duplicate documents (same filename, keep the latest)"""
    conn = sqlite3.connect('ragdb.db')
    cursor = conn.cursor()
    
    # Find duplicates
    cursor.execute("""
        SELECT filename, COUNT(*) as count
        FROM documents 
        GROUP BY filename 
        HAVING COUNT(*) > 1
    """)
    
    duplicates = cursor.fetchall()
    
    if not duplicates:
        print("✅ No duplicate documents found!")
        conn.close()
        return
    
    print(f"🔍 Found {len(duplicates)} files with duplicates:")
    
    deleted_count = 0
    for filename, count in duplicates:
        print(f"\n📄 {filename} has {count} copies")
        
        # Get all versions of this file, ordered by creation date (newest first)
        cursor.execute("""
            SELECT id, title, created_at 
            FROM documents 
            WHERE filename = ? 
            ORDER BY created_at DESC
        """, (filename,))
        
        versions = cursor.fetchall()
        
        # Keep the first (newest), delete the rest
        for i, (doc_id, title, created_at) in enumerate(versions):
            if i == 0:
                print(f"   ✅ Keeping: {title or filename} (newest - {created_at})")
            else:
                cursor.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
                print(f"   🗑️  Deleted: {title or filename} (older - {created_at})")
                deleted_count += 1
    
    conn.commit()
    conn.close()
    
    print(f"\n🎉 Deleted {deleted_count} duplicate documents!")

def delete_all_documents():
    """Delete ALL documents (with confirmation)"""
    print("⚠️  WARNING: This will delete ALL documents!")
    print("This action cannot be undone!")
    
    confirm = input("Type 'DELETE ALL' to confirm: ")
    
    if confirm != "DELETE ALL":
        print("❌ Operation cancelled.")
        return
    
    conn = sqlite3.connect('ragdb.db')
    cursor = conn.cursor()
    
    # Count documents before deletion
    cursor.execute("SELECT COUNT(*) FROM documents")
    count = cursor.fetchone()[0]
    
    # Delete all documents
    cursor.execute("DELETE FROM documents")
    conn.commit()
    conn.close()
    
    print(f"🗑️  Deleted all {count} documents!")

def delete_old_documents(days=7):
    """Delete documents older than specified days"""
    from datetime import datetime, timedelta
    
    cutoff_date = datetime.now() - timedelta(days=days)
    cutoff_str = cutoff_date.isoformat()
    
    conn = sqlite3.connect('ragdb.db')
    cursor = conn.cursor()
    
    # Find old documents
    cursor.execute("""
        SELECT id, title, filename, created_at 
        FROM documents 
        WHERE created_at < ?
        ORDER BY created_at
    """, (cutoff_str,))
    
    old_docs = cursor.fetchall()
    
    if not old_docs:
        print(f"✅ No documents older than {days} days found!")
        conn.close()
        return
    
    print(f"🔍 Found {len(old_docs)} documents older than {days} days:")
    
    for doc_id, title, filename, created_at in old_docs:
        print(f"   - {title or filename} (uploaded: {created_at})")
    
    confirm = input(f"\nDelete these {len(old_docs)} old documents? (y/N): ")
    
    if confirm.lower() != 'y':
        print("❌ Operation cancelled.")
        conn.close()
        return
    
    # Delete old documents
    cursor.execute("DELETE FROM documents WHERE created_at < ?", (cutoff_str,))
    deleted_count = cursor.rowcount
    conn.commit()
    conn.close()
    
    print(f"🗑️  Deleted {deleted_count} old documents!")

def interactive_cleanup():
    """Interactive cleanup menu"""
    while True:
        print("\n🧹 Document Cleanup Menu")
        print("=" * 30)
        print("1. List all documents")
        print("2. Delete duplicate documents (keep newest)")
        print("3. Delete specific document by ID")
        print("4. Delete documents older than X days")
        print("5. Delete ALL documents (⚠️  DANGER)")
        print("6. Exit")
        
        choice = input("\nEnter your choice (1-6): ").strip()
        
        if choice == '1':
            documents = list_documents()
            
        elif choice == '2':
            delete_duplicates()
            
        elif choice == '3':
            documents = list_documents()
            if documents:
                doc_id = input("\nEnter document ID to delete: ").strip()
                delete_document(doc_id)
            
        elif choice == '4':
            try:
                days = int(input("Delete documents older than how many days? "))
                delete_old_documents(days)
            except ValueError:
                print("❌ Please enter a valid number of days.")
                
        elif choice == '5':
            delete_all_documents()
            
        elif choice == '6':
            print("👋 Goodbye!")
            break
            
        else:
            print("❌ Invalid choice. Please enter 1-6.")

def quick_cleanup():
    """Quick cleanup - remove duplicates and show summary"""
    print("🧹 Quick Document Cleanup")
    print("=" * 30)
    
    # Show current status
    conn = sqlite3.connect('ragdb.db')
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM documents")
    total_docs = cursor.fetchone()[0]
    conn.close()
    
    print(f"📊 Current documents: {total_docs}")
    
    # Remove duplicates
    delete_duplicates()
    
    # Show final status
    conn = sqlite3.connect('ragdb.db')
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM documents")
    final_docs = cursor.fetchone()[0]
    conn.close()
    
    print(f"📊 Documents after cleanup: {final_docs}")
    print(f"🎉 Cleanup complete! Removed {total_docs - final_docs} duplicates.")

if __name__ == "__main__":
    if not os.path.exists('ragdb.db'):
        print("❌ Database file 'ragdb.db' not found!")
        print("Make sure you're running this from the correct directory.")
        exit(1)
    
    print("🧹 RAG Pipeline Document Cleanup Tool")
    print("=" * 40)
    
    # Quick cleanup by default
    quick_cleanup()
    
    # Ask if user wants interactive mode
    print("\nWould you like to use interactive cleanup mode for more options?")
    choice = input("Enter 'y' for interactive mode, or any key to exit: ")
    
    if choice.lower() == 'y':
        interactive_cleanup()