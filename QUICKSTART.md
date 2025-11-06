# Quick Start Guide

Follow these steps to get the MongoDB-LangGraph POC up and running quickly.

## Prerequisites Check

Make sure you have:
- ✅ Docker installed and running
- ✅ Python 3.8+ installed
- ✅ Node.js 16+ installed
- ✅ Git (optional, if cloning)

## Step-by-Step Setup

### 1️⃣ Start MongoDB (30 seconds)

```bash
# From project root
docker-compose up -d

# Wait for MongoDB to be ready
# You should see: "mongodb-langgraph-poc" container running
docker ps
```

### 2️⃣ Setup Backend (2 minutes)

```bash
# Navigate to backend
cd backend

# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate  # On macOS/Linux
# OR
# venv\Scripts\activate   # On Windows

# Install dependencies
pip install -r requirements.txt

# Configure OpenAI API key (optional)
# Edit .env file and replace:
# OPENAI_API_KEY=your_actual_api_key_here
# Note: If you don't have an API key, the app will use mock responses

# Start the backend server
python -m src.app
```

You should see:
```
✅ Successfully connected to MongoDB
✅ Memory store initialized
✅ LangGraph agent initialized
✅ All services initialized successfully
 * Running on http://0.0.0.0:5000
```

**Keep this terminal open!**

### 3️⃣ Setup Frontend (2 minutes)

Open a **new terminal** window:

```bash
# Navigate to frontend
cd frontend

# Install dependencies
npm install

# Start the React development server
npm start
```

Your browser should automatically open to `http://localhost:3000`

If not, manually open: **http://localhost:3000**

## 🎉 You're Ready!

You should now see the chat interface. Try these:

1. **Send a message**: Type "Hello, how are you?" and press Send
2. **Test memory**: Ask follow-up questions referencing previous messages
3. **View history**: Click "View History" to see all messages stored in MongoDB
4. **New session**: Click "New Session" to start fresh
5. **Clear session**: Click "Clear Session" to delete messages

## 🧪 Testing Short-term Memory

Try this conversation to test memory:

1. You: "My name is Alice"
2. Bot: [responds]
3. You: "What is my name?"
4. Bot: [should remember "Alice"]
5. You: "I like pizza"
6. Bot: [responds]
7. You: "What food do I like?"
8. Bot: [should remember "pizza"]

## 🛑 Stopping the Application

1. **Stop Frontend**: Press `Ctrl+C` in the frontend terminal
2. **Stop Backend**: Press `Ctrl+C` in the backend terminal
3. **Stop MongoDB**: 
   ```bash
   docker-compose down
   ```

## 🔍 Verify Everything is Working

### Check Backend
Open: `http://localhost:5000/health`

Should return:
```json
{
  "status": "healthy",
  "service": "MongoDB-LangGraph POC",
  "mongodb_connected": true
}
```

### Check Frontend
Open: `http://localhost:3000`

Should see the chat interface.

### Check MongoDB
```bash
# View MongoDB logs
docker logs mongodb-langgraph-poc

# Access MongoDB shell (optional)
docker exec -it mongodb-langgraph-poc mongosh
```

## ❓ Common Issues

### Issue: Port 5000 already in use
```bash
# Find and kill the process using port 5000
lsof -i :5000
kill -9 <PID>
```

### Issue: Port 3000 already in use
The React app will offer to run on port 3001 instead. Accept it.

### Issue: MongoDB connection failed
```bash
# Restart MongoDB
docker-compose restart

# Check if it's running
docker ps
```

### Issue: Module not found (Python)
Make sure virtual environment is activated:
```bash
source venv/bin/activate  # macOS/Linux
```

### Issue: Module not found (React)
```bash
# Reinstall dependencies
cd frontend
rm -rf node_modules package-lock.json
npm install
```

## 📚 Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Explore the [API endpoints](README.md#-api-endpoints)
- Check out the [project structure](README.md#️-project-structure)
- Add your OpenAI API key for real LLM responses

## 💡 Tips

- **Mock Mode**: Without an OpenAI API key, the bot uses mock responses to test the architecture
- **Session IDs**: Each session is isolated with its own conversation history
- **Memory Limit**: Only the last 5 messages are used as context (configurable)
- **MongoDB Data**: Persists between restarts (stored in Docker volume)

---

**Need help?** Check the [README.md](README.md) or create an issue.
