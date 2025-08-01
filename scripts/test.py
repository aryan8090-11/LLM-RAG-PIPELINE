#!/usr/bin/env python3
"""Test script for RAG Pipeline."""

import os
import sys
import requests
import time
import json
from pathlib import Path


class RAGTester:
    """Test the RAG Pipeline API."""
    
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api/v1"
        self.document_id = None
        self.query_id = None
    
    def test_health(self):
        """Test health endpoint."""
        print("Testing health endpoint...")
        try:
            response = requests.get(f"{self.base_url}/health")
            if response.status_code == 200:
                print("✓ Health check passed")
                return True
            else:
                print(f"✗ Health check failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"✗ Health check failed: {e}")
            return False
    
    def test_system_status(self):
        """Test system status endpoint."""
        print("Testing system status...")
        try:
            response = requests.get(f"{self.api_url}/status")
            if response.status_code == 200:
                data = response.json()
                print(f"✓ System status: {data['status']}")
                print(f"  - Documents: {data['database']['documents']['total']}")
                print(f"  - Vector store: {data['vector_store']['status']}")
                print(f"  - LLM providers: {list(data['llm_providers']['health'].keys())}")
                return True
            else:
                print(f"✗ System status failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"✗ System status failed: {e}")
            return False
    
    def create_test_document(self):
        """Create a test document."""
        print("Creating test document...")
        
        # Create a simple text file
        test_content = """
        This is a test document for the RAG Pipeline system.
        
        The RAG (Retrieval-Augmented Generation) pipeline combines information retrieval 
        with language model generation to provide accurate, contextual responses.
        
        Key components include:
        1. Document processing and chunking
        2. Vector embeddings and similarity search
        3. Language model integration
        4. Response generation with context
        
        This system supports multiple document formats including PDF, DOCX, and text files.
        It can handle up to 20 documents with a maximum of 1000 pages each.
        
        The vector database uses FAISS for efficient similarity search, and the system
        supports multiple LLM providers including OpenAI, Google Gemini, and Anthropic Claude.
        """
        
        # Save to temporary file
        test_file_path = "test_document.txt"
        with open(test_file_path, "w") as f:
            f.write(test_content)
        
        try:
            with open(test_file_path, "rb") as f:
                files = {"file": ("test_document.txt", f, "text/plain")}
                data = {
                    "title": "Test Document",
                    "description": "A test document for the RAG Pipeline",
                    "metadata": json.dumps({"category": "test", "source": "automated_test"})
                }
                
                response = requests.post(f"{self.api_url}/documents/upload", files=files, data=data)
                
                if response.status_code == 200:
                    result = response.json()
                    self.document_id = result["id"]
                    print(f"✓ Document uploaded successfully: {self.document_id}")
                    return True
                else:
                    print(f"✗ Document upload failed: {response.status_code}")
                    print(response.text)
                    return False
        
        except Exception as e:
            print(f"✗ Document upload failed: {e}")
            return False
        
        finally:
            # Clean up test file
            if os.path.exists(test_file_path):
                os.remove(test_file_path)
    
    def wait_for_processing(self, max_wait=60):
        """Wait for document processing to complete."""
        print("Waiting for document processing...")
        
        if not self.document_id:
            print("✗ No document ID available")
            return False
        
        start_time = time.time()
        while time.time() - start_time < max_wait:
            try:
                response = requests.get(f"{self.api_url}/documents/{self.document_id}")
                if response.status_code == 200:
                    data = response.json()
                    status = data["status"]
                    
                    if status == "processed":
                        print(f"✓ Document processed successfully")
                        print(f"  - Chunks: {data['chunk_count']}")
                        print(f"  - Words: {data['word_count']}")
                        return True
                    elif status == "failed":
                        print(f"✗ Document processing failed: {data.get('processing_error', 'Unknown error')}")
                        return False
                    else:
                        print(f"  Processing status: {status}")
                        time.sleep(2)
                else:
                    print(f"✗ Failed to check document status: {response.status_code}")
                    return False
            
            except Exception as e:
                print(f"✗ Error checking document status: {e}")
                return False
        
        print("✗ Document processing timed out")
        return False
    
    def test_query(self):
        """Test querying the document."""
        print("Testing document query...")
        
        queries = [
            "What is RAG?",
            "How many documents can the system handle?",
            "What are the key components of the system?",
            "Which LLM providers are supported?"
        ]
        
        for query in queries:
            try:
                data = {
                    "query": query,
                    "max_results": 3,
                    "temperature": 0.7
                }
                
                response = requests.post(f"{self.api_url}/query", json=data)
                
                if response.status_code == 200:
                    result = response.json()
                    self.query_id = result["query_id"]
                    print(f"✓ Query successful: '{query}'")
                    print(f"  - Response length: {len(result['response'])} chars")
                    print(f"  - Chunks found: {result['chunks_found']}")
                    print(f"  - Total time: {result['total_time']:.2f}s")
                    print(f"  - Response preview: {result['response'][:100]}...")
                    print()
                else:
                    print(f"✗ Query failed: {response.status_code}")
                    print(response.text)
                    return False
            
            except Exception as e:
                print(f"✗ Query failed: {e}")
                return False
        
        return True
    
    def test_query_history(self):
        """Test query history endpoint."""
        print("Testing query history...")
        
        try:
            response = requests.get(f"{self.api_url}/query/history")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✓ Query history retrieved: {data['total']} queries")
                return True
            else:
                print(f"✗ Query history failed: {response.status_code}")
                return False
        
        except Exception as e:
            print(f"✗ Query history failed: {e}")
            return False
    
    def test_document_list(self):
        """Test document listing."""
        print("Testing document listing...")
        
        try:
            response = requests.get(f"{self.api_url}/documents")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✓ Document list retrieved: {data['total']} documents")
                return True
            else:
                print(f"✗ Document list failed: {response.status_code}")
                return False
        
        except Exception as e:
            print(f"✗ Document list failed: {e}")
            return False
    
    def cleanup(self):
        """Clean up test data."""
        print("Cleaning up test data...")
        
        # Delete test document
        if self.document_id:
            try:
                response = requests.delete(f"{self.api_url}/documents/{self.document_id}")
                if response.status_code == 200:
                    print("✓ Test document deleted")
                else:
                    print(f"⚠️  Failed to delete test document: {response.status_code}")
            except Exception as e:
                print(f"⚠️  Failed to delete test document: {e}")
    
    def run_all_tests(self):
        """Run all tests."""
        print("🚀 Starting RAG Pipeline API Tests\n")
        
        tests = [
            ("Health Check", self.test_health),
            ("System Status", self.test_system_status),
            ("Document Upload", self.create_test_document),
            ("Document Processing", lambda: self.wait_for_processing()),
            ("Document Query", self.test_query),
            ("Query History", self.test_query_history),
            ("Document List", self.test_document_list),
        ]
        
        passed = 0
        total = len(tests)
        
        for test_name, test_func in tests:
            print(f"\n--- {test_name} ---")
            if test_func():
                passed += 1
            else:
                print(f"❌ {test_name} failed")
        
        # Cleanup
        print(f"\n--- Cleanup ---")
        self.cleanup()
        
        # Results
        print(f"\n🏁 Test Results: {passed}/{total} tests passed")
        
        if passed == total:
            print("🎉 All tests passed!")
            return True
        else:
            print("❌ Some tests failed")
            return False


def main():
    """Main test function."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Test RAG Pipeline API")
    parser.add_argument("--url", default="http://localhost:8000", help="Base URL for the API")
    parser.add_argument("--no-cleanup", action="store_true", help="Skip cleanup after tests")
    
    args = parser.parse_args()
    
    tester = RAGTester(args.url)
    
    try:
        success = tester.run_all_tests()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️  Tests interrupted by user")
        if not args.no_cleanup:
            tester.cleanup()
        sys.exit(1)


if __name__ == "__main__":
    main()