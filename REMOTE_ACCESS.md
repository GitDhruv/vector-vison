# RAG Service - Remote Access Setup

## Overview
The RAG API service runs on your device/server and colleagues can query it from their devices over the network.

---

## Step 1: Get Your Machine IP Address

### On macOS (your device):
```bash
ipconfig getifaddr en0
# or
ifconfig | grep "inet " | grep -v 127.0.0.1
```

This will show something like: `192.168.x.x` or `10.x.x.x`

### On Linux:
```bash
hostname -I
```

### On Windows:
```bash
ipconfig
```

Look for IPv4 Address (e.g., 192.168.x.x)

---

## Step 2: Start the API Service (on your device)

```bash
# Install dependencies
python3.13 -m pip install -r requirements.txt

# Start the API
python3.13 api.py
```

The service will run on `http://0.0.0.0:5000` (accessible from any device on your network)

---

## Step 3: Share Instructions with Colleagues

Colleagues should do the following from their devices:

### Option A: Using Python Client (Easy)

1. **Copy the client file** - Get `rag_client.py` from you
2. **Install requests library:**
   ```bash
   pip install requests
   ```

3. **Create a query script:**
   ```python
   from rag_client import RAGClient
   
   # Replace with your machine's IP
   client = RAGClient("http://192.168.x.x:5000")
   
   # Query the service
   result = client.query("What is customer profile?")
   print(result["answer"])
   print("Sources:", len(result["sources"]))
   ```

### Option B: Using curl (Command Line)

```bash
# Check if service is running
curl http://192.168.x.x:5000/health

# Send a query
curl -X POST http://192.168.x.x:5000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What is customer profile?", "top_k": 10}'
```

### Option C: Using Python Requests Directly

```python
import requests

BASE_URL = "http://192.168.x.x:5000"

# Query the service
response = requests.post(
    f"{BASE_URL}/query",
    json={"query": "Your question here", "top_k": 10}
)

data = response.json()
print("Answer:", data["answer"])
print("Sources:", len(data["sources"]))
```

---

## Troubleshooting

### "Connection refused" or "Connection timed out"
- Check service is running: `python3.13 api.py`
- Verify correct IP address (not localhost or 127.0.0.1 from other devices)
- Check firewall allows port 5000

### "Module not found" errors
- Ensure dependencies installed: `python3.13 -m pip install -r requirements.txt`

### Slow responses
- Check network latency
- Verify `.env` credentials are correct
- ChromaDB might need indexing

---

## Network Access Notes

- **Same WiFi**: Use IP address from Step 1 (e.g., 192.168.x.x)
- **Different Network**: Need to set up tunneling or port forwarding
- **Production**: Deploy to cloud (AWS, Azure, GCP) for public access

---

## Example Response

```json
{
  "answer": "Customer profile contains details about user preferences, purchase history, and account information...",
  "sources": [
    {
      "filename": "01_Customer_Profile.sql",
      "chunk_number": 0,
      "start_line": 1,
      "end_line": 50,
      "content": "CREATE TABLE customer_profile..."
    }
  ]
}
```
