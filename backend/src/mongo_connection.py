"""MongoDB connection handler for LangGraph integration."""

import os
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class MongoDBConnection:
    """Manages MongoDB connection and database operations."""
    
    def __init__(self):
        self.uri = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
        self.db_name = os.getenv('MONGODB_DB_NAME', 'langgraph_memory_poc')
        self.client = None
        self.db = None
        
    def connect(self):
        """Establish connection to MongoDB."""
        try:
            self.client = MongoClient(self.uri)
            # Test the connection
            self.client.admin.command('ping')
            self.db = self.client[self.db_name]
            print(f"✅ Successfully connected to MongoDB at {self.uri}")
            return True
        except ConnectionFailure as e:
            print(f"❌ Failed to connect to MongoDB: {e}")
            return False
    
    def get_collection(self, collection_name):
        """Get a specific collection from the database."""
        if self.db is None:
            raise Exception("Database not connected. Call connect() first.")
        return self.db[collection_name]
    
    def close(self):
        """Close the MongoDB connection."""
        if self.client:
            self.client.close()
            print("✅ MongoDB connection closed")

# Global instance
mongo_connection = MongoDBConnection()
