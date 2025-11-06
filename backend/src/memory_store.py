"""MongoDB-based memory store for LangGraph short-term memory."""

from datetime import datetime
from typing import Dict, List, Any, Optional
from .mongo_connection import mongo_connection


class MongoMemoryStore:
    """Manages short-term conversation memory in MongoDB for LangGraph."""
    
    def __init__(self, collection_name: str = "conversation_memory"):
        self.collection_name = collection_name
        self.collection = None
        self.drafts_collection = None
        
    def initialize(self):
        """Initialize the memory store collection."""
        self.collection = mongo_connection.get_collection(self.collection_name)
        # Create index on session_id for faster queries
        self.collection.create_index("session_id")
        self.collection.create_index("timestamp")
        
        # Initialize drafts collection
        self.drafts_collection = mongo_connection.get_collection("message_drafts")
        self.drafts_collection.create_index([("session_id", 1), ("user_id", 1)], unique=True)
        
        print(f"✅ Memory store initialized with collection: {self.collection_name}")
    
    def save_message(self, session_id: str, role: str, content: str, metadata: Optional[Dict] = None):
        """
        Save a message to the memory store.
        
        Args:
            session_id: Unique identifier for the conversation session
            role: Role of the message sender (e.g., 'user', 'assistant', 'system')
            content: The message content
            metadata: Additional metadata for the message
        """
        message = {
            "session_id": session_id,
            "role": role,
            "content": content,
            "metadata": metadata or {},
            "timestamp": datetime.utcnow()
        }
        result = self.collection.insert_one(message)
        return str(result.inserted_id)
    
    def get_conversation_history(self, session_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Retrieve conversation history for a session.
        
        Args:
            session_id: The session identifier
            limit: Maximum number of messages to retrieve (default: 10 for short-term memory)
        
        Returns:
            List of message dictionaries ordered by timestamp
        """
        messages = self.collection.find(
            {"session_id": session_id}
        ).sort("timestamp", 1).limit(limit)
        
        result = []
        for msg in messages:
            result.append({
                "role": msg["role"],
                "content": msg["content"],
                "metadata": msg.get("metadata", {}),
                "timestamp": msg["timestamp"].isoformat()
            })
        return result
    
    def get_recent_messages(self, session_id: str, count: int = 5) -> List[Dict[str, Any]]:
        """
        Get the most recent N messages from a session.
        
        Args:
            session_id: The session identifier
            count: Number of recent messages to retrieve
        
        Returns:
            List of recent message dictionaries
        """
        messages = self.collection.find(
            {"session_id": session_id}
        ).sort("timestamp", -1).limit(count)
        
        # Reverse to get chronological order
        result = []
        for msg in reversed(list(messages)):
            result.append({
                "role": msg["role"],
                "content": msg["content"],
                "metadata": msg.get("metadata", {}),
                "timestamp": msg["timestamp"].isoformat()
            })
        return result
    
    def clear_session(self, session_id: str) -> int:
        """
        Clear all messages for a specific session.
        
        Args:
            session_id: The session identifier to clear
        
        Returns:
            Number of messages deleted
        """
        result = self.collection.delete_many({"session_id": session_id})
        return result.deleted_count
    
    def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        """
        Get summary statistics for a session.
        
        Args:
            session_id: The session identifier
        
        Returns:
            Dictionary with session statistics
        """
        pipeline = [
            {"$match": {"session_id": session_id}},
            {"$group": {
                "_id": "$role",
                "count": {"$sum": 1}
            }}
        ]
        
        role_counts = {}
        for doc in self.collection.aggregate(pipeline):
            role_counts[doc["_id"]] = doc["count"]
        
        total_messages = self.collection.count_documents({"session_id": session_id})
        
        # Get first and last message timestamps
        first_msg = self.collection.find_one(
            {"session_id": session_id},
            sort=[("timestamp", 1)]
        )
        last_msg = self.collection.find_one(
            {"session_id": session_id},
            sort=[("timestamp", -1)]
        )
        
        return {
            "session_id": session_id,
            "total_messages": total_messages,
            "role_distribution": role_counts,
            "first_message_time": first_msg["timestamp"].isoformat() if first_msg else None,
            "last_message_time": last_msg["timestamp"].isoformat() if last_msg else None
        }
    
    def list_active_sessions(self, hours: int = 24) -> List[str]:
        """
        List all active sessions within the specified time window.
        
        Args:
            hours: Number of hours to look back for active sessions
        
        Returns:
            List of active session IDs
        """
        cutoff_time = datetime.utcnow()
        from datetime import timedelta
        cutoff_time = cutoff_time - timedelta(hours=hours)
        
        pipeline = [
            {"$match": {"timestamp": {"$gte": cutoff_time}}},
            {"$group": {"_id": "$session_id"}},
            {"$sort": {"_id": 1}}
        ]
        
        sessions = [doc["_id"] for doc in self.collection.aggregate(pipeline)]
        return sessions
    
    def list_user_sessions(self, user_id: str, hours: int = 24) -> List[str]:
        """
        List all sessions for a specific user within the specified time window.
        
        Args:
            user_id: The user ID to filter sessions for
            hours: Number of hours to look back for active sessions
        
        Returns:
            List of session IDs for the user
        """
        cutoff_time = datetime.utcnow()
        from datetime import timedelta
        cutoff_time = cutoff_time - timedelta(hours=hours)
        
        pipeline = [
            {"$match": {
                "timestamp": {"$gte": cutoff_time},
                "metadata.user_id": user_id
            }},
            {"$group": {"_id": "$session_id"}},
            {"$sort": {"_id": 1}}
        ]
        
        sessions = [doc["_id"] for doc in self.collection.aggregate(pipeline)]
        return sessions
    
    def save_draft(self, session_id: str, user_id: str, draft_text: str):
        """
        Save or update draft message for a session.
        
        Args:
            session_id: Session identifier
            user_id: User identifier
            draft_text: Draft message text
        """
        from datetime import datetime
        
        if not draft_text or not draft_text.strip():
            # If draft is empty, delete it
            self.drafts_collection.delete_one({
                "session_id": session_id,
                "user_id": user_id
            })
            return
        
        # Upsert draft
        self.drafts_collection.update_one(
            {
                "session_id": session_id,
                "user_id": user_id
            },
            {
                "$set": {
                    "draft_text": draft_text,
                    "updated_at": datetime.utcnow()
                }
            },
            upsert=True
        )
    
    def get_draft(self, session_id: str, user_id: str) -> str:
        """
        Get draft message for a session.
        
        Args:
            session_id: Session identifier
            user_id: User identifier
        
        Returns:
            Draft text or empty string if no draft exists
        """
        draft = self.drafts_collection.find_one({
            "session_id": session_id,
            "user_id": user_id
        })
        
        return draft["draft_text"] if draft else ""


# Global instance
memory_store = MongoMemoryStore()
