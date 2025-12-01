import { useState, useRef } from "react";

export default function ChatStream() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const eventSourceRef = useRef(null);

  const sendMessage = () => {
    if (!input) return;

    setMessages((prev) => [...prev, { role: "user", text: input }]);

    // SSE
    const es = new EventSourcePolyfill("http://localhost:5000/api/stream", {
      method: "POST",
      body: JSON.stringify({ prompt: input }),
      headers: { "Content-Type": "application/json" },
    });

    let botMessage = "";

    es.onmessage = (e) => {
      if (e.data === "[DONE]") {
        setMessages((prev) => [
          ...prev,
          { role: "assistant", text: botMessage },
        ]);
        es.close();
        return;
      }

      // gabung kata
      const word = JSON.parse(e.data);
      botMessage += word + " ";
    };

    es.onerror = (err) => {
      console.error("SSE error:", err);
      es.close();
    };

    setInput("");
  };

  return (
    <div className="p-4">
      <div className="mb-2">
        {messages.map((m, idx) => (
          <div
            key={idx}
            className={m.role === "user" ? "text-right" : "text-left"}
          >
            {m.text}
          </div>
        ))}
      </div>
      <input
        type="text"
        className="border p-2 w-full"
        value={input}
        onChange={(e) => setInput(e.target.value)}
        onKeyDown={(e) => e.key === "Enter" && sendMessage()}
      />
    </div>
  );
}
