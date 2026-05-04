import { useState } from "react";
import "./App.css";

function App() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const [token, setToken] = useState("");
  const [botId, setBotId] = useState("");
  const [message, setMessage] = useState("");
  const [chat, setChat] = useState([]);
  const [loading, setLoading] = useState(false);

  const API = "http://127.0.0.1:8000";

  // 🔐 SIGNUP
  const signup = async () => {
    console.log("SIGNUP CLICKED");

    const res = await fetch(`${API}/signup`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });

    const data = await res.json();
    console.log("SIGNUP RESPONSE:", data);

    if (res.ok) {
      alert("Signup successful ✅");
    } else {
      alert(data.detail || "Signup failed ❌");
    }
  };

  // 🔐 LOGIN
  const login = async () => {
    console.log("LOGIN CLICKED");

    const res = await fetch(`${API}/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });

    const data = await res.json();
    console.log("LOGIN RESPONSE:", data);

    if (res.ok) {
      setToken(data.token);
      alert("Login successful ✅");
    } else {
      alert(data.detail || "Login failed ❌");
    }
  };

  // 🤖 CREATE BOT
  const createBot = async () => {
    console.log("CREATE BOT CLICKED");

    const res = await fetch(`${API}/create-bot?token=${token}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: "MyBot" }),
    });

    const data = await res.json();
    console.log("CREATE BOT RESPONSE:", data);

    if (res.ok) {
      setBotId(data.bot_id);
      alert("Bot created ✅");
    } else {
      alert(data.detail || "Failed to create bot ❌");
    }
  };

  // 📄 UPLOAD PDF
  const uploadPDF = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    console.log("UPLOADING FILE:", file.name);

    const formData = new FormData();
    formData.append("file", file);

    const res = await fetch(`${API}/upload-pdf/${botId}`, {
      method: "POST",
      body: formData,
    });

    const data = await res.json();
    console.log("UPLOAD RESPONSE:", data);

    if (res.ok) {
      alert("PDF uploaded ✅");
    } else {
      alert(data.detail || "Upload failed ❌");
    }
  };

  // 💬 CHAT
  const sendMessage = async () => {
    if (!message.trim()) return;

    setChat((prev) => [...prev, { role: "user", text: message }]);
    setLoading(true);

    console.log("SENDING MESSAGE:", message);

    const res = await fetch(`${API}/chat/${botId}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });

    const data = await res.json();
    console.log("CHAT RESPONSE:", data);

    setChat((prev) => [...prev, { role: "bot", text: data.reply }]);
    setMessage("");
    setLoading(false);
  };

  return (
    <div className="container">
      <h2>AI SaaS Chatbot</h2>

      {/* 🔐 AUTH */}
      <div className="auth-box">
        <input
          placeholder="Email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <input
          type="password"
          placeholder="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />

        <button onClick={signup}>Signup</button>
        <button onClick={login}>Login</button>
      </div>

      {/* STATUS */}
      <p>
        <b>Login:</b> {token ? "✅ Logged In" : "❌ Not Logged In"}
      </p>
      <p>
        <b>Bot:</b> {botId ? "✅ Created" : "❌ Not Created"}
      </p>

      {/* BOT */}
      <button onClick={createBot} disabled={!token}>
        Create Bot
      </button>

      <br />
      <br />

      <input
        type="file"
        onChange={uploadPDF}
        disabled={!botId}
      />

      {/* CHAT */}
      <div className="chat-box">
        {chat.map((msg, i) => (
          <div
            key={i}
            className={msg.role === "user" ? "user-msg" : "bot-msg"}
          >
            {msg.text}
          </div>
        ))}

        {loading && (
          <div className="bot-msg typing">
            <span></span><span></span><span></span>
          </div>
        )}
      </div>

      <div className="input-area">
        <input
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Ask something..."
          disabled={!botId}
        />
        <button onClick={sendMessage} disabled={!botId}>
          Send
        </button>
      </div>
    </div>
  );
}

export default App;