"""
rag_client.py

Simple Python client for the RAG API service.
Colleagues can use this to query the service from their devices.

Usage:
------
from rag_client import RAGClient

client = RAGClient("http://your-ip:5000")
result = client.query("What is customer profile?")
print(result["answer"])
"""

import requests
from typing import Optional, List, Dict


class RAGClient:
    """Client for interacting with the RAG API service"""
    
    def __init__(self, base_url: str = "http://localhost:5000", timeout: int = 30):
        """
        Initialize RAG client
        
        Args:
            base_url: Base URL of the RAG API (e.g., "http://192.168.x.x:5000")
            timeout: Request timeout in seconds
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
    
    def health_check(self) -> bool:
        """Check if the service is running"""
        try:
            response = requests.get(
                f"{self.base_url}/health",
                timeout=self.timeout
            )
            return response.status_code == 200
        except requests.exceptions.RequestException:
            return False
    
    def query(
        self,
        query_text: str,
        top_k: int = 10
    ) -> Dict:
        """
        Query the RAG system
        
        Args:
            query_text: The question to ask
            top_k: Number of relevant chunks to retrieve (default: 10)
        
        Returns:
            Dictionary with:
            - answer: LLM response
            - sources: List of source documents with metadata
        
        Raises:
            requests.exceptions.RequestException: If API call fails
        """
        payload = {
            "query": query_text,
            "top_k": top_k
        }
        
        response = requests.post(
            f"{self.base_url}/query",
            json=payload,
            timeout=self.timeout
        )
        
        response.raise_for_status()
        return response.json()
    
    def query_simple(self, query_text: str) -> str:
        """
        Quick query - just returns the answer without sources
        
        Args:
            query_text: The question to ask
        
        Returns:
            Answer string
        """
        result = self.query(query_text)
        return result.get("answer", "No answer found")


# Example usage
if __name__ == "__main__":
    # Initialize client
    # Change IP to your machine's IP address if accessing from another device
    client = RAGClient("http://localhost:5000")
    
    # Check if service is running
    if not client.health_check():
        print("❌ Service is not running. Start it with: python3.13 api.py")
        exit(1)
    
    print("✅ Service is running\n")
    
    # Example queries
    queries = [
        "What is customer profile?",
        "Tell me about the database schema",
        "What files are available?"
    ]
    
    for question in queries:
        print(f"Q: {question}")
        try:
            result = client.query(question, top_k=3)
            print(f"A: {result['answer']}\n")
            print(f"📄 Sources: {len(result['sources'])} documents\n")
        except Exception as e:
            print(f"Error: {e}\n")
