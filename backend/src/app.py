"""Flask application for MongoDB-LangGraph integration POC."""

import os
import uuid
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from .mongo_connection import mongo_connection
from .memory_store import memory_store
from .langgraph_agent import langgraph_agent
from .auth import authenticate, is_valid_user

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for frontend communication

# Configuration
app.config['JSON_SORT_KEYS'] = False


def initialize_services():
    """Initialize all backend services."""
    try:
        # Connect to MongoDB
        if not mongo_connection.connect():
            raise Exception("Failed to connect to MongoDB")
        
        # Initialize memory store
        memory_store.initialize()
        
        # Initialize LangGraph agent
        langgraph_agent.initialize()
        
        print("✅ All services initialized successfully")
        return True
    except Exception as e:
        print(f"❌ Service initialization failed: {e}")
        return False


@app.route('/api/login', methods=['POST'])
def login():
    """Login endpoint."""
    try:
        data = request.get_json()
        
        if not data or 'username' not in data or 'password' not in data:
            return jsonify({"error": "Username and password required"}), 400
        
        username = data['username']
        password = data['password']
        
        if authenticate(username, password):
            return jsonify({
                "success": True,
                "username": username,
                "message": "Login successful"
            })
        else:
            return jsonify({
                "success": False,
                "error": "Invalid credentials"
            }), 401
    
    except Exception as e:
        return jsonify({
            "error": str(e),
            "status": "error"
        }), 500


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "service": "MongoDB-LangGraph POC",
        "mongodb_connected": mongo_connection.client is not None
    })


@app.route('/api/chat', methods=['POST'])
def chat():
    """
    Chat endpoint to send messages and receive responses.
    
    Expected JSON body:
    {
        "session_id": "optional-session-id",
        "message": "user message",
        "user_id": "username"
    }
    """
    try:
        data = request.get_json()
        
        if not data or 'message' not in data:
            return jsonify({"error": "Message is required"}), 400
        
        if 'user_id' not in data:
            return jsonify({"error": "User ID required"}), 401
        
        user_message = data['message']
        session_id = data.get('session_id', str(uuid.uuid4()))
        user_id = data['user_id']
        
        # Process message through LangGraph agent (it saves user message internally)
        response = langgraph_agent.process_message(session_id, user_message, user_id)
        
        return jsonify({
            "session_id": session_id,
            "message": user_message,
            "response": response,
            "status": "success"
        })
    
    except Exception as e:
        return jsonify({
            "error": str(e),
            "status": "error"
        }), 500


@app.route('/api/history/<session_id>', methods=['GET'])
def get_history(session_id):
    """
    Get conversation history for a session.
    
    Query parameters:
    - limit: Maximum number of messages (default: 10)
    """
    try:
        limit = request.args.get('limit', 10, type=int)
        history = memory_store.get_conversation_history(session_id, limit=limit)
        
        return jsonify({
            "session_id": session_id,
            "history": history,
            "count": len(history)
        })
    
    except Exception as e:
        return jsonify({
            "error": str(e),
            "status": "error"
        }), 500


@app.route('/api/session/<session_id>/summary', methods=['GET'])
def get_session_summary(session_id):
    """Get summary statistics for a session."""
    try:
        summary = memory_store.get_session_summary(session_id)
        return jsonify(summary)
    
    except Exception as e:
        return jsonify({
            "error": str(e),
            "status": "error"
        }), 500


@app.route('/api/session/<session_id>', methods=['DELETE'])
def clear_session(session_id):
    """Clear all messages for a specific session."""
    try:
        deleted_count = memory_store.clear_session(session_id)
        return jsonify({
            "session_id": session_id,
            "deleted_count": deleted_count,
            "status": "success"
        })
    
    except Exception as e:
        return jsonify({
            "error": str(e),
            "status": "error"
        }), 500


@app.route('/api/sessions', methods=['GET'])
def list_sessions():
    """List all active sessions within a time window for a specific user."""
    try:
        hours = request.args.get('hours', 24, type=int)
        user_id = request.args.get('user_id')
        
        if not user_id:
            return jsonify({"error": "User ID required"}), 401
        
        sessions = memory_store.list_user_sessions(user_id=user_id, hours=hours)
        
        return jsonify({
            "sessions": sessions,
            "count": len(sessions),
            "time_window_hours": hours
        })
    
    except Exception as e:
        return jsonify({
            "error": str(e),
            "status": "error"
        }), 500


@app.route('/api/context/<session_id>', methods=['GET'])
def get_context(session_id):
    """Get recent conversation context for a session."""
    try:
        count = request.args.get('count', 5, type=int)
        context = langgraph_agent.get_conversation_context(session_id, message_count=count)
        
        return jsonify({
            "session_id": session_id,
            "context": context,
            "count": len(context)
        })
    
    except Exception as e:
        return jsonify({
            "error": str(e),
            "status": "error"
        }), 500


@app.route('/api/draft/save', methods=['POST'])
def save_draft():
    """Save draft message for a session."""
    try:
        data = request.get_json()
        
        if not data or 'session_id' not in data or 'user_id' not in data:
            return jsonify({"error": "session_id and user_id required"}), 400
        
        session_id = data['session_id']
        user_id = data['user_id']
        draft_text = data.get('draft_text', '')
        
        memory_store.save_draft(session_id, user_id, draft_text)
        
        return jsonify({
            "status": "success",
            "message": "Draft saved"
        })
    
    except Exception as e:
        return jsonify({
            "error": str(e),
            "status": "error"
        }), 500


@app.route('/api/draft/<session_id>', methods=['GET'])
def get_draft(session_id):
    """Get draft message for a session."""
    try:
        user_id = request.args.get('user_id')
        
        if not user_id:
            return jsonify({"error": "user_id required"}), 400
        
        draft = memory_store.get_draft(session_id, user_id)
        
        return jsonify({
            "session_id": session_id,
            "draft_text": draft if draft else "",
            "status": "success"
        })
    
    except Exception as e:
        return jsonify({
            "error": str(e),
            "status": "error"
        }), 500


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({
        "error": "Endpoint not found",
        "status": "error"
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    return jsonify({
        "error": "Internal server error",
        "status": "error"
    }), 500


def run_server():
    """Run the Flask development server."""
    port = int(os.getenv('FLASK_PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
    
    app.run(host='0.0.0.0', port=port, debug=debug)


if __name__ == '__main__':
    if initialize_services():
        run_server()
    else:
        print("❌ Failed to start server due to initialization errors")
