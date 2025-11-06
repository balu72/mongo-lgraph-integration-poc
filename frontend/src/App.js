import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import './App.css';
import Login from './Login';

const API_BASE_URL = 'http://localhost:5000';

function App() {
  const [currentUser, setCurrentUser] = useState(null);
  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [messageCount, setMessageCount] = useState(0);
  const [showHistory, setShowHistory] = useState(false);
  const [history, setHistory] = useState([]);
  const [showSessionList, setShowSessionList] = useState(false);
  const [availableSessions, setAvailableSessions] = useState([]);
  const messagesEndRef = useRef(null);
  const draftTimerRef = useRef(null);

  useEffect(() => {
    // Check for existing login
    const savedUser = localStorage.getItem('username');
    if (savedUser) {
      setCurrentUser(savedUser);
    }
  }, []);

  useEffect(() => {
    // Generate initial session ID when user logs in
    if (currentUser && !sessionId) {
      generateNewSession();
    }
  }, [currentUser, sessionId]);

  useEffect(() => {
    // Load draft message for current session from server
    if (sessionId && currentUser) {
      loadDraftFromServer();
    }
  }, [sessionId, currentUser]);

  const loadDraftFromServer = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/draft/${sessionId}?user_id=${currentUser}`);
      if (response.data.draft_text) {
        setInputMessage(response.data.draft_text);
      }
    } catch (error) {
      console.error('Error loading draft:', error);
    }
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const generateNewSession = () => {
    const newSessionId = 'session_' + Math.random().toString(36).substr(2, 9);
    setSessionId(newSessionId);
    setMessages([]);
    setMessageCount(0);
    setInputMessage(''); // Clear input
  };

  const loadExistingSession = async (existingSessionId) => {
    if (!existingSessionId || !existingSessionId.trim()) {
      alert('Please enter a valid session ID');
      return;
    }

    try {
      // Fetch history for this session
      const response = await axios.get(`${API_BASE_URL}/api/history/${existingSessionId}`);
      
      if (response.data.history && response.data.history.length > 0) {
        // Load the session
        setSessionId(existingSessionId);
        
        // Convert history to message format
        const loadedMessages = response.data.history.map(msg => ({
          role: msg.role,
          content: msg.content,
          timestamp: msg.timestamp
        }));
        
        setMessages(loadedMessages);
        setMessageCount(response.data.count);
        alert(`Loaded session with ${response.data.count} messages`);
      } else {
        // Session exists but has no messages, still allow using it
        setSessionId(existingSessionId);
        setMessages([]);
        setMessageCount(0);
        alert('Session loaded (no previous messages found)');
      }
    } catch (error) {
      console.error('Error loading session:', error);
      alert('Error loading session. Starting with this session ID anyway.');
      setSessionId(existingSessionId);
      setMessages([]);
      setMessageCount(0);
    }
  };
  
  const saveDraftToServer = async (text) => {
    if (sessionId && currentUser) {
      try {
        await axios.post(`${API_BASE_URL}/api/draft/save`, {
          session_id: sessionId,
          user_id: currentUser,
          draft_text: text
        });
      } catch (error) {
        console.error('Error saving draft:', error);
      }
    }
  };

  const handleInputChange = (e) => {
    const text = e.target.value;
    setInputMessage(text);
    
    // Debounce draft saving
    if (draftTimerRef.current) {
      clearTimeout(draftTimerRef.current);
    }
    
    draftTimerRef.current = setTimeout(() => {
      saveDraftToServer(text);
    }, 1000); // Save after 1s of no typing (reduce server calls)
  };

  const handleLoadSession = async () => {
    try {
      // Fetch available sessions for current user
      const response = await axios.get(`${API_BASE_URL}/api/sessions?hours=168&user_id=${currentUser}`); // Last 7 days
      
      if (response.data.sessions && response.data.sessions.length > 0) {
        // Get session details for each
        const sessionsWithDetails = await Promise.all(
          response.data.sessions.map(async (sid) => {
            try {
              // Get summary
              const summaryRes = await axios.get(`${API_BASE_URL}/api/session/${sid}/summary`);
              
              // Get first message as preview
              const historyRes = await axios.get(`${API_BASE_URL}/api/history/${sid}?limit=1`);
              const firstMessage = historyRes.data.history && historyRes.data.history.length > 0
                ? historyRes.data.history[0].content
                : 'No messages';
              
              return {
                id: sid,
                firstMessage: firstMessage,
                ...summaryRes.data
              };
            } catch (error) {
              return {
                id: sid,
                firstMessage: 'Error loading preview',
                total_messages: 0,
                last_message_time: null
              };
            }
          })
        );
        
        // Sort by last activity (most recent first)
        sessionsWithDetails.sort((a, b) => {
          if (!a.last_message_time) return 1;
          if (!b.last_message_time) return -1;
          return new Date(b.last_message_time) - new Date(a.last_message_time);
        });
        
        setAvailableSessions(sessionsWithDetails);
        setShowSessionList(true);
      } else {
        alert('No sessions found in the last 7 days.');
      }
    } catch (error) {
      console.error('Error fetching sessions:', error);
      alert('Error loading sessions list.');
    }
  };

  const sendMessage = async () => {
    if (!inputMessage.trim() || isLoading) return;

    const userMessage = inputMessage.trim();
    setInputMessage('');
    
    // Clear draft when message is sent
    if (sessionId && currentUser) {
      saveDraftToServer(''); // Clear from server
    }
    
    setIsLoading(true);

    // Add user message to UI
    const newUserMessage = {
      role: 'user',
      content: userMessage,
      timestamp: new Date().toISOString()
    };
    setMessages(prev => [...prev, newUserMessage]);

    try {
      const response = await axios.post(`${API_BASE_URL}/api/chat`, {
        session_id: sessionId,
        message: userMessage,
        user_id: currentUser
      });

      // Add assistant response to UI
      const assistantMessage = {
        role: 'assistant',
        content: response.data.response,
        timestamp: new Date().toISOString()
      };
      setMessages(prev => [...prev, assistantMessage]);
      setMessageCount(prev => prev + 2); // user + assistant

    } catch (error) {
      console.error('Error sending message:', error);
      const errorMessage = {
        role: 'system',
        content: 'Error: Could not connect to backend. Please ensure the Flask server is running.',
        timestamp: new Date().toISOString()
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const clearSession = async () => {
    if (!sessionId) return;
    
    try {
      await axios.delete(`${API_BASE_URL}/api/session/${sessionId}`);
      setMessages([]);
      setMessageCount(0);
    } catch (error) {
      console.error('Error clearing session:', error);
    }
  };

  const viewHistory = async () => {
    if (!sessionId) return;
    
    try {
      const response = await axios.get(`${API_BASE_URL}/api/history/${sessionId}`);
      setHistory(response.data.history);
      setShowHistory(true);
    } catch (error) {
      console.error('Error fetching history:', error);
    }
  };

  const handleLogin = (username) => {
    setCurrentUser(username);
  };

  const handleLogout = () => {
    localStorage.removeItem('username');
    setCurrentUser(null);
    setSessionId(null);
    setMessages([]);
    setMessageCount(0);
  };

  // Show login if not authenticated
  if (!currentUser) {
    return <Login onLoginSuccess={handleLogin} />;
  }

  return (
    <div className="App">
      <header className="app-header">
        <div className="header-content">
          <div>
            <h1>🤖 MongoDB-LangGraph Integration POC</h1>
            <p className="subtitle">Short-term Memory Chat with Flask Backend</p>
          </div>
          <div className="user-info">
            <span className="user-badge">👤 {currentUser}</span>
            <button onClick={handleLogout} className="btn btn-logout">
              Logout
            </button>
          </div>
        </div>
      </header>

      <div className="main-content">
        {/* Session Info Panel */}
        <div className="session-panel">
          <div className="session-info">
            <h3>Session Info</h3>
            <div className="info-item">
              <span className="label">Messages:</span>
              <span className="value">{messageCount}</span>
            </div>
          </div>

          <div className="session-actions">
            <button onClick={generateNewSession} className="btn btn-primary">
              New Session
            </button>
            <button onClick={handleLoadSession} className="btn btn-success">
              Load Session
            </button>
            <button onClick={clearSession} className="btn btn-danger">
              Clear Session
            </button>
            <button onClick={viewHistory} className="btn btn-secondary">
              View History
            </button>
          </div>

          <div className="memory-info">
            <h4>Short-term Memory</h4>
            <p className="info-text">
              The agent maintains context from your last <strong>10 messages</strong> 
              stored in MongoDB for intelligent responses.
            </p>
          </div>
        </div>

        {/* Chat Area */}
        <div className="chat-container">
          <div className="chat-header">
            <h2>Chat</h2>
          </div>
          
          <div className="chat-messages">
            {messages.length === 0 ? (
              <div className="welcome-message">
                <h3>Welcome! 👋</h3>
                <p>Start a conversation to test MongoDB-LangGraph integration.</p>
                <ul>
                  <li>Messages are stored in MongoDB</li>
                  <li>LangGraph maintains short-term memory</li>
                  <li>Context is preserved across messages</li>
                </ul>
              </div>
            ) : (
              messages.map((msg, index) => (
                <div key={index} className={`message message-${msg.role}`}>
                  <div className="message-header">
                    <span className="message-role">
                      {msg.role === 'user' ? '👤 You' : msg.role === 'assistant' ? '🤖 Assistant' : '⚠️ System'}
                    </span>
                    <span className="message-time">
                      {new Date(msg.timestamp).toLocaleTimeString()}
                    </span>
                  </div>
                  <div className="message-content">{msg.content}</div>
                </div>
              ))
            )}
            <div ref={messagesEndRef} />
          </div>

          <div className="chat-input-container">
            <textarea 
              value={inputMessage}
              onChange={handleInputChange}
              onKeyPress={handleKeyPress}
              className="chat-input" 
              placeholder="Type your message here... (cloud auto-saved)"
              rows="3"
              disabled={isLoading}
            />
            <button 
              onClick={sendMessage} 
              className="btn btn-send"
              disabled={isLoading || !inputMessage.trim()}
            >
              {isLoading ? 'Sending...' : 'Send'}
            </button>
          </div>
        </div>
      </div>

      {/* Session List Modal */}
      {showSessionList && (
        <div className="modal" onClick={() => setShowSessionList(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2>Available Sessions</h2>
              <button className="modal-close" onClick={() => setShowSessionList(false)}>
                &times;
              </button>
            </div>
            <div className="modal-body">
              {availableSessions.length === 0 ? (
                <p>No sessions available</p>
              ) : (
                <div className="session-list">
                  {availableSessions.map((session, index) => (
                    <div 
                      key={index} 
                      className="session-list-item"
                      onClick={() => {
                        loadExistingSession(session.id);
                        setShowSessionList(false);
                      }}
                    >
                      <div className="session-list-header">
                        <span className="session-list-count">
                          {session.total_messages} messages
                        </span>
                      </div>
                      <div className="session-list-preview">
                        {session.firstMessage.length > 100 
                          ? session.firstMessage.substring(0, 100) + '...' 
                          : session.firstMessage}
                      </div>
                      <div className="session-list-footer">
                        <span className="session-list-id">{session.id}</span>
                        <span className="session-list-time">
                          {session.last_message_time ? 
                            new Date(session.last_message_time).toLocaleString() : 
                            'Unknown'
                          }
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* History Modal */}
      {showHistory && (
        <div className="modal" onClick={() => setShowHistory(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2>Conversation History</h2>
              <button className="modal-close" onClick={() => setShowHistory(false)}>
                &times;
              </button>
            </div>
            <div className="modal-body">
              {history.length === 0 ? (
                <p>No history available</p>
              ) : (
                history.map((msg, index) => (
                  <div key={index} className="history-item">
                    <div className="history-header">
                      <span className="history-role">{msg.role}</span>
                      <span className="history-time">
                        {new Date(msg.timestamp).toLocaleString()}
                      </span>
                    </div>
                    <div className="history-content">{msg.content}</div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
