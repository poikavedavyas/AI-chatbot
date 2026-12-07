import "./App.css";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { useState, useEffect, useRef } from "react";

function App() {
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState([]);

  const [loading, setLoading] = useState(false);

  const [conversationId, setConversationId] = useState(null);
  const [conversations, setConversations] = useState([]);

  const [token, setToken] = useState(null);
  const [userId, setUserId] = useState(null);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const [authMode, setAuthMode] = useState("login");

  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function handleResponse(response) {
    if (response.status === 401) {
      logout();
      alert("Session expired. Please login again.");
      throw new Error("Unauthorized");
    }

    if (!response.ok) {
      throw new Error("Something went wrong");
    }

    return response.json();
  }

  async function sendMessage() {
    if (message.trim() === "") {
      return;
    }

    setLoading(true);

    // Add the latest user message to existing history
    const updatedMessages = [
      ...messages,
      {
        role: "user",
        content: message
      }
    ];

    try {
      const response = await fetch("http://127.0.0.1:8000/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token}`
        },
        body: JSON.stringify({
          messages: updatedMessages,
          conversation_id: conversationId
        })
      });

      const data = await handleResponse(response);
      setConversationId(data.conversation_id);

      await loadConversations();

      // Add both user message and AI response to history
      setMessages([
        ...updatedMessages,
        {
          role: "assistant",
          content: data.bot_reply
        }
      ]);

      setMessage("");

    } catch (error) {
      console.log("Error:", error);
      alert("Unable to connect to the chatbot. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  async function loadConversation(id) {
    try {
      const response = await fetch(
        `http://127.0.0.1:8000/conversations/${id}`,
        {
          headers: {
            "Authorization": `Bearer ${token}`
          }
        }
      );

      const data = await handleResponse(response);

      setMessages(data.messages);

      setConversationId(data.conversation_id);
      

    } catch (error) {
      console.log("Error loading conversation:", error);
    }
  }

  async function loadConversations() {
    try {
      const response = await fetch(
        "http://127.0.0.1:8000/conversations",
        {
          headers: {
            "Authorization": `Bearer ${token}`
          }
        }
      );

      const data = await handleResponse(response);

      setConversations(data.conversations);

    } catch (error) {
      console.log("Error loading conversations:", error);
    }
  }

  async function deleteConversation(id) {
    const confirmDelete = window.confirm(
      "Are you sure you want to delete this conversation?"
    );

    if (!confirmDelete) {
      return;
    }

    try {
      const response = await fetch(
        `http://127.0.0.1:8000/conversations/${id}`,
        {
          method: "DELETE",
          headers: {
            "Authorization": `Bearer ${token}`
          }
        }
      );

      await handleResponse(response);
      // If the deleted conversation is currently open,
      // clear the chat window.
      if (conversationId === id) {
        setMessages([]);
        setConversationId(null);
        setMessage("");
      }

      // Refresh the sidebar.
      await loadConversations();

    } catch (error) {
      console.log("Delete error:", error);
      alert("Unable to delete conversation.");
    }
  }

  async function register() {
    try {
      const response = await fetch("http://127.0.0.1:8000/register", {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          email: email,
          password: password
        })
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Registration failed");
      }

      alert("Registration successful! Please login.");

      setAuthMode("login");
      setPassword("");

    } catch (error) {
      console.log("Registration error:", error);
      alert(error.message);
    }
  }

  async function login() {
    try {
      const response = await fetch("http://127.0.0.1:8000/login", {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          email: email,
          password: password
        })
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Login failed");
      }

      setToken(data.access_token);
      setUserId(data.user_id);

      alert("Login successful!");

    } catch (error) {
      console.log("Login error:", error);
      alert(error.message);
    }
  }

  function logout() {
    setToken(null);
    setUserId(null);
    setMessages([]);
    setConversations([]);
    setConversationId(null);
    setMessage("");
    setEmail("");
    setPassword("");
  }

  useEffect(() => {
  if (token) {
    loadConversations();
  }
}, [token]);

  

  return (
    <>
      {token ? (
        <div className="app-layout">

          {/* Sidebar */}
          <div className="sidebar">
            <h2>My Chats</h2>

            <button
              onClick={() => {
                setMessages([]);
                setConversationId(null);
                setMessage("");
              }}
            >
              + New Chat
            </button>

            <div className="conversation-list">
              {conversations.map((chat) => (
                <div
                  key={chat.id}
                  className={`conversation-item ${
                    conversationId === chat.id ? "active" : ""
                  }`}
                >
                  <span onClick={() => loadConversation(chat.id)}>
                    {chat.title}
                  </span>

                  <button onClick={() => deleteConversation(chat.id)}>
                    Delete
                  </button>
                </div>
              ))}
            </div>
          </div>

          {/* Main Chat Area */}
          <div className="chat-container">

            <div className="chat-header">
              <h1>My AI Chatbot</h1>

              <button onClick={logout}>
                Logout
              </button>
            </div>

            {/* Chat History */}
            <div className="chat-history">

              {messages.map((msg, index) => (
                <div
                  key={index}
                  className={`message ${msg.role}`}
                >
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {msg.content}
                  </ReactMarkdown>
                </div>
              ))}

              <div ref={bottomRef}></div>

            </div>

            {/* Message Input */}
            <div className="input-area">

              <input
                type="text"
                placeholder="Enter your message..."
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !loading) {
                    sendMessage();
                  }
                }}
              />

              <button
                onClick={sendMessage}
                disabled={loading}
              >
                {loading ? "Sending..." : "Send"}
              </button>

            </div>

          </div>
        </div>

      ) : (

        /* Login / Registration */
        <div className="login-container">

          <h1>
            {authMode === "login"
              ? "AI Chatbot Login"
              : "Create Account"}
          </h1>

          <input
            type="email"
            placeholder="Enter your email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />

          <input
            type="password"
            placeholder="Enter your password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />

          <button onClick={authMode === "login" ? login : register}>
            {authMode === "login" ? "Login" : "Register"}
          </button>

          {authMode === "login" ? (
            <p>
              Don't have an account?{" "}
              <button onClick={() => setAuthMode("register")}>
                Register
              </button>
            </p>
          ) : (
            <p>
              Already have an account?{" "}
              <button onClick={() => setAuthMode("login")}>
                Login
              </button>
            </p>
          )}

        </div>
      )}
    </>
  );

}
export default App;
