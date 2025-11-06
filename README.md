# MongoDB-LangGraph Integration POC

A proof-of-concept demonstrating the integration of MongoDB with LangGraph for short-term memory management in a conversational AI application. Features a React frontend and Flask backend.

## 🏗️ Architecture

```
┌─────────────────┐
│  React Frontend │
│   (Port 3000)   │
└────────┬────────┘
         │
         │ HTTP/REST API
         │
┌────────▼────────┐
│  Flask Backend  │
│   (Port 5000)   │
└────────┬────────┘
         │
         ├──► LangGraph Agent
         │    (Short-term Memory)
         │
         └──► MongoDB
              (Docker Container)
              (Port 27017)
```

## 🚀 Features

- **Short-term Memory**: Maintains context from the last 5 messages
- **MongoDB Integration**: Persistent conversation storage
- **LangGraph**: State management for conversational AI
- **React UI**: Modern, responsive chat interface
- **Session Management**: Multiple conversation sessions
- **History Viewer**: View past conversations
- **Docker Support**: Easy MongoDB setup

## 📋 Prerequisites

- Python 3.8+
- Node.js 16+
- Docker and Docker Compose
- OpenAI API Key (optional, falls back to mock responses)

## 🛠️ Setup Instructions

### 1. Start MongoDB with Docker

```bash
# Start MongoDB container
docker-compose up -d

# Verify MongoDB is running
docker ps
```

### 2. Setup Backend (Flask)

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
# Edit backend/.env and add your OpenAI API key
# OPENAI_API_KEY=your_api_key_here
```

### 3. Setup Frontend (React)

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install
```

## 🎮 Running the Application

### Start Backend Server

```bash
# From the backend directory with venv activated
cd backend
python -m src.app
```

The Flask server will start on `http://localhost:5000`

### Start Frontend Development Server

```bash
# From the frontend directory
cd frontend
npm start
```

The React app will start on `http://localhost:3000`

## 🧪 Testing the Integration

1. Open your browser to `http://localhost:3000`
2. Start a new session (automatic on load)
3. Send messages to test the conversation
4. Try these test scenarios:
   - Send multiple messages to test context preservation
   - Use "View History" to see stored messages
   - Clear session and start fresh
   - Create new sessions to test isolation

## 📡 API Endpoints

### Chat
- **POST** `/api/chat`
  ```json
  {
    "session_id": "optional-session-id",
    "message": "user message"
  }
  ```

### History
- **GET** `/api/history/<session_id>?limit=10`

### Session Management
- **DELETE** `/api/session/<session_id>` - Clear session
- **GET** `/api/session/<session_id>/summary` - Get session stats
- **GET** `/api/sessions?hours=24` - List active sessions

### Context
- **GET** `/api/context/<session_id>?count=5` - Get recent context

## 🔧 Configuration

### Backend Configuration (backend/.env)

```env
MONGODB_URI=mongodb://localhost:27017/
MONGODB_DB_NAME=langgraph_memory_poc
OPENAI_API_KEY=your_openai_api_key_here
FLASK_PORT=5000
FLASK_DEBUG=True
```

### MongoDB Configuration (docker-compose.yml)

The MongoDB container is configured to:
- Run on port 27017
- Store data in a Docker volume
- Auto-create the database on first connection

## 🗂️ Project Structure

```
mongo-lgraph-integration-poc/
├── backend/
│   ├── src/
│   │   ├── __init__.py
│   │   ├── app.py              # Flask application
│   │   ├── mongo_connection.py # MongoDB connection handler
│   │   ├── memory_store.py     # Memory management
│   │   └── langgraph_agent.py  # LangGraph agent
│   ├── requirements.txt
│   └── .env
├── frontend/
│   ├── public/
│   │   └── index.html
│   ├── src/
│   │   ├── App.js              # Main React component
│   │   ├── App.css             # Styles
│   │   ├── index.js            # Entry point
│   │   └── index.css
│   └── package.json
├── docker-compose.yml
└── README.md
```

## 💡 How It Works

### Short-term Memory Implementation

1. **Message Storage**: Every user and assistant message is stored in MongoDB with:
   - Session ID
   - Role (user/assistant/system)
   - Content
   - Timestamp
   - Metadata

2. **Context Retrieval**: Before generating a response, the agent:
   - Fetches the last 5 messages from MongoDB
   - Builds conversation context
   - Includes context in the LLM prompt

3. **LangGraph Integration**:
   - State management for conversation flow
   - Agent node processes messages
   - Action node handles extensions (tools, etc.)

### MongoDB Schema

```javascript
{
  _id: ObjectId,
  session_id: String,
  role: String,           // 'user', 'assistant', 'system'
  content: String,
  metadata: Object,
  timestamp: ISODate
}
```

## 🐛 Troubleshooting

### MongoDB Connection Issues
```bash
# Check if MongoDB is running
docker ps

# View MongoDB logs
docker logs mongodb-langgraph-poc

# Restart MongoDB
docker-compose restart
```

### Backend Issues
```bash
# Check if port 5000 is available
lsof -i :5000

# View backend logs
# Check terminal where backend is running
```

### Frontend Issues
```bash
# Clear npm cache
npm cache clean --force

# Reinstall dependencies
rm -rf node_modules package-lock.json
npm install
```

## 🔒 Security Notes

- The `.env` file contains sensitive information (API keys)
- Never commit `.env` to version control
- Use environment variables in production
- Implement proper authentication for production use

## 📈 Future Enhancements

- [ ] User authentication
- [ ] Long-term memory with vector search
- [ ] Multi-user support
- [ ] Tool integration (web search, calculations, etc.)
- [ ] Conversation summarization
- [ ] Export/import conversations
- [ ] Rate limiting and usage tracking

## 📝 License

This is a proof-of-concept project for demonstration purposes.

## 🤝 Contributing

This is a POC project. Feel free to fork and extend for your needs.

## 📧 Support

For issues or questions, please create an issue in the repository.
