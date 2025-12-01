import { useState, useRef, useEffect } from "react";
import { generateMessage } from "./api.js";
import { FaUser, FaRobot } from "react-icons/fa";

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const messagesEndRef = useRef(null);

  // Auto scroll ke bawah saat ada pesan baru
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async () => {
    if (!input.trim()) return;

    const userMsg = { role: "user", content: input };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");

    const reply = await generateMessage(input);
    const botMsg = { role: "assistant", content: reply };
    setMessages((prev) => [...prev, botMsg]);
  };

  return (
    <div className="flex items-center justify-center min-h-screen bg-gradient-to-b from-blue-50 to-white p-4">
      <div className="w-full max-w-md h-[90vh] bg-white rounded-2xl shadow-xl flex flex-col">
        {/* Header */}
        <div className="text-center py-4 border-b">
          <h1 className="text-2xl font-bold text-blue-600">Chat Jimmy</h1>
        </div>

        {/* Chat Box */}
        <div className="flex-1 overflow-y-auto p-4 space-y-3 flex flex-col justify-end">
          {messages.map((m, i) => (
            <div
              key={i}
              className={`flex items-start ${
                m.role === "user" ? "justify-end" : "justify-start"
              }`}
            >
              {/* Icon selalu di kiri */}
              <div className="flex-shrink-0">
                {m.role === "assistant" ? (
                  <FaRobot className="w-6 h-6 mr-2 text-gray-500 mt-1" />
                ) : (
                  <FaUser className="w-6 h-6 mr-2 text-blue-500 mt-1" />
                )}
              </div>

              {/* Bubble */}
              <div
                className={`max-w-xs px-4 py-2 rounded-xl shadow-md break-words ${
                  m.role === "user"
                    ? "bg-blue-500 text-white rounded-br-none"
                    : "bg-gray-200 text-gray-800 rounded-bl-none"
                }`}
              >
                {m.content}
              </div>
            </div>
          ))}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Box */}
        <div className="flex p-4 border-t gap-2">
          <input
            type="text"
            className="flex-1 border rounded-full px-4 py-2 focus:outline-none focus:ring-2 focus:ring-blue-400"
            placeholder="Tulis pesan..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && sendMessage()}
          />
          <button
            onClick={sendMessage}
            className="bg-blue-500 text-white px-4 py-2 rounded-full hover:bg-blue-600 transition"
          >
            Kirim
          </button>
        </div>
      </div>
    </div>
  );
}

export default App;
