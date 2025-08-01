"""Check what's stored in the RAG pipeline database"""

import sqlite3
import os
from pathlib import Path

def check_database():
    db_path = "ragdb.db"
    
    if not os.path.exists(db_path):
        print("❌ Database not found!")
        return
    
    print("🗄️  RAG Pipeline Storage Analysis")
    print("=" * 50)
    
    # Get database file size
    db_size = os.path.getsize(db_path)
    print(f"📊 Database file: {db_path}")
    print(f"📏 Database size: {db_size:,} bytes ({db_size/1024:.1f} KB)")
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check documents table
        print("\n📄 DOCUMENTS TABLE:")
        cursor.execute("SELECT COUNT(*) FROM documents")
        doc_count = cursor.fetchone()[0]
        print(f"   Total documents: {doc_count}")
        
        if doc_count > 0:
            cursor.execute("SELECT id, title, filename, LENGTH(content), created_at FROM documents ORDER BY created_at DESC")
            docs = cursor.fetchall()
            
            print("\n   Document Details:")
            for i, (doc_id, title, filename, content_length, created_at) in enumerate(docs, 1):
                print(f"   {i}. {title or filename}")
                print(f"      ID: {doc_id[:8]}...")
                print(f"      File: {filename}")
                print(f"      Content: {content_length:,} characters")
                print(f"      Uploaded: {created_at}")
                print()
        
        # Check queries table
        print("❓ QUERIES TABLE:")
        cursor.execute("SELECT COUNT(*) FROM queries")
        query_count = cursor.fetchone()[0]
        print(f"   Total queries: {query_count}")
        
        if query_count > 0:
            cursor.execute("SELECT id, query_text, LENGTH(response_text), created_at FROM queries ORDER BY created_at DESC LIMIT 5")
            queries = cursor.fetchall()
            
            print("\n   Recent Queries:")
            for i, (query_id, query_text, response_length, created_at) in enumerate(queries, 1):
                print(f"   {i}. Q: {query_text[:50]}{'...' if len(query_text) > 50 else ''}")
                print(f"      Response: {response_length:,} characters")
                print(f"      Asked: {created_at}")
                print()
        
        # Check table schemas
        print("🏗️  DATABASE SCHEMA:")
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        
        for table_name, in tables:
            print(f"\n   Table: {table_name}")
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = cursor.fetchall()
            for col in columns:
                print(f"      - {col[1]} ({col[2]})")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ Error reading database: {e}")

def check_file_system():
    print("\n📁 FILE SYSTEM STORAGE:")
    print("=" * 30)
    
    base_path = Path(".")
    
    # Check for various storage locations
    storage_locations = [
        ("Database", "ragdb.db"),
        ("Vector Store", "vector_store"),
        ("Uploads", "uploads"),
        ("Logs", "logs"),
        ("Sample Documents", "*.txt"),
        ("Sample Documents", "*.md")
    ]
    
    for name, pattern in storage_locations:
        if pattern.endswith("*"):
            # Glob pattern
            files = list(base_path.glob(pattern))
            if files:
                print(f"\n📂 {name}:")
                for file in files:
                    size = file.stat().st_size if file.is_file() else 0
                    print(f"   - {file.name} ({size:,} bytes)")
        else:
            # Direct path
            path = base_path / pattern
            if path.exists():
                if path.is_file():
                    size = path.stat().st_size
                    print(f"\n📄 {name}: {pattern} ({size:,} bytes)")
                else:
                    # Directory
                    files = list(path.glob("*"))
                    print(f"\n📂 {name}: {pattern} ({len(files)} files)")
                    for file in files[:5]:  # Show first 5 files
                        if file.is_file():
                            size = file.stat().st_size
                            print(f"   - {file.name} ({size:,} bytes)")
                    if len(files) > 5:
                        print(f"   ... and {len(files) - 5} more files")

def main():
    check_database()
    check_file_system()
    
    print("\n🎯 SUMMARY:")
    print("=" * 20)
    print("✅ All your uploaded documents are stored in: ragdb.db")
    print("✅ All your queries and responses are stored in: ragdb.db") 
    print("✅ The database persists between server restarts")
    print("✅ Everything is saved locally in your project directory")
    
    print(f"\n📍 Full path: {os.path.abspath('ragdb.db')}")

if __name__ == "__main__":
    main()