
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
