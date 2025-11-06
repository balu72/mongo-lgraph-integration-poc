"""LangGraph agent with MongoDB-backed short-term memory."""

import os
from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from dotenv import load_dotenv
from .memory_store import memory_store

load_dotenv()


class AgentState(TypedDict):
    """State for the LangGraph agent."""
    messages: Annotated[Sequence[BaseMessage], "The messages in the conversation"]
    session_id: str


class LangGraphAgent:
    """LangGraph agent with MongoDB short-term memory integration."""
    
    def __init__(self):
        self.llm = None
        self.graph = None
        self.app = None
        
    def initialize(self):
        """Initialize the LangGraph agent."""
        # Get LLM provider configuration
        llm_provider = os.getenv('LLM_PROVIDER', 'ollama').lower()
        
        if llm_provider == 'openai':
            # Initialize OpenAI LLM
            api_key = os.getenv('OPENAI_API_KEY')
            if not api_key or api_key == 'your_openai_api_key_here':
                raise ValueError("OPENAI_API_KEY is required for OpenAI provider")
            
            self.llm = ChatOpenAI(
                temperature=0.7,
                model="gpt-3.5-turbo",
                api_key=api_key
            )
            print("✅ Using OpenAI LLM")
        
        elif llm_provider == 'ollama':
            # Initialize Ollama (local Llama)
            ollama_base_url = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
            ollama_model = os.getenv('OLLAMA_MODEL', 'llama3.2')
            
            self.llm = ChatOllama(
                base_url=ollama_base_url,
                model=ollama_model,
                temperature=0.7
            )
            print(f"✅ Using Ollama LLM ({ollama_model}) at {ollama_base_url}")
        
        else:
            raise ValueError(f"Invalid LLM_PROVIDER: {llm_provider}. Use 'openai' or 'ollama'")
        
        # Build the graph
        self._build_graph()
        print("✅ LangGraph agent initialized")
    
    def _build_graph(self):
        """Build the LangGraph state graph."""
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("agent", self._agent_node)
        workflow.add_node("action", self._action_node)
        
        # Set entry point
        workflow.set_entry_point("agent")
        
        # Add edges
        workflow.add_edge("agent", "action")
        workflow.add_edge("action", END)
        
        # Compile the graph
        self.app = workflow.compile()
    
    def _agent_node(self, state: AgentState):
        """Process the agent's response."""
        session_id = state.get("session_id", "default")
        messages = state.get("messages", [])
        
        if not messages:
            return state
        
        # Get the last user message
        last_message = messages[-1]
        
        # Load conversation history from MongoDB (excluding current message)
        # Retrieve more messages to account for potential duplicates
        history = memory_store.get_recent_messages(session_id, count=30)
        
        # Build context from history, excluding the current message to avoid duplication
        context_messages = []
        current_msg_content = last_message.content.strip().lower()
        
        for msg in history:
            # Skip if this is the same as the current message (avoid duplication)
            if msg["role"] == "user" and msg["content"].strip().lower() == current_msg_content:
                continue
                
            if msg["role"] == "user":
                context_messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                context_messages.append(AIMessage(content=msg["content"]))
        
        # Limit to last 10 messages for short-term memory  
        context_messages = context_messages[-10:] if len(context_messages) > 10 else context_messages
        
        # Add system message for context
        system_msg = SystemMessage(
            content="You are a helpful AI assistant. The conversation history below shows our previous messages. "
                    "When the user shares new information, simply acknowledge it naturally without mentioning if they said it before. "
                    "When the user asks a question, answer directly using relevant information from the history. "
                    "Be conversational and helpful. Don't ask for confirmation or mention repetitions."
        )
        
        # Combine with current message
        full_messages = [system_msg] + context_messages + [last_message]
        
        # Get response from LLM
        response = self.llm.invoke(full_messages)
        response_content = response.content
        
        # Create AI message
        ai_message = AIMessage(content=response_content)
        
        # Save to memory store
        memory_store.save_message(
            session_id=session_id,
            role="assistant",
            content=response_content
        )
        
        # Update state
        new_messages = list(messages) + [ai_message]
        return {**state, "messages": new_messages}
    
    def _action_node(self, state: AgentState):
        """Handle any actions (placeholder for future extensions)."""
        # This node can be extended to handle tool calls, external actions, etc.
        return state
    
    def process_message(self, session_id: str, user_message: str, user_id: str = None):
        """
        Process a user message and return the agent's response.
        
        Args:
            session_id: Session identifier for memory persistence
            user_message: The user's input message
            user_id: User identifier for multi-user support
        
        Returns:
            The agent's response string
        """
        # Save user message to memory with user_id
        metadata = {"user_id": user_id} if user_id else {}
        memory_store.save_message(
            session_id=session_id,
            role="user",
            content=user_message,
            metadata=metadata
        )
        
        # Create initial state
        initial_state = {
            "messages": [HumanMessage(content=user_message)],
            "session_id": session_id
        }
        
        # Run the graph
        result = self.app.invoke(initial_state)
        
        # Extract the last message (agent's response)
        if result["messages"]:
            last_message = result["messages"][-1]
            return last_message.content
        
        return "I apologize, but I couldn't generate a response."
    
    def get_conversation_context(self, session_id: str, message_count: int = 5):
        """
        Get recent conversation context for a session.
        
        Args:
            session_id: Session identifier
            message_count: Number of recent messages to retrieve
        
        Returns:
            List of recent messages
        """
        return memory_store.get_recent_messages(session_id, count=message_count)


# Global instance
langgraph_agent = LangGraphAgent()
