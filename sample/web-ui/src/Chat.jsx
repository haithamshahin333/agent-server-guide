// Layer 3: a browser client for the Agent Server.
// useStream owns the thread, the run submission, the event stream and the message list.
import { useState } from "react";
import { useStream } from "@langchain/react";

// Same-origin path served by the BFF proxy in vite.config.js. Never the server's real URL plus a key.
const API_URL = `${window.location.origin}/agent`;
const ASSISTANT_ID = new URLSearchParams(window.location.search).get("assistant") ?? "agent";

export function Chat() {
  const [input, setInput] = useState("");
  // Keep the thread id so a reload rejoins the same conversation (the server stores it).
  const [threadId, setThreadId] = useState(() => sessionStorage.getItem("threadId"));

  const stream = useStream({
    apiUrl: API_URL,
    assistantId: ASSISTANT_ID, // a graph id from langgraph.json, or an assistant id
    threadId,
    onThreadId(id) {
      setThreadId(id);
      if (id) sessionStorage.setItem("threadId", id);
      else sessionStorage.removeItem("threadId");
    },
  });

  function send(event) {
    event.preventDefault();
    const text = input.trim();
    if (!text) return;
    stream.submit({ messages: [{ type: "human", content: text }] });
    setInput("");
  }

  return (
    <main>
      <header>
        <h1>Agent Server chat</h1>
        <p>
          assistant <code>{ASSISTANT_ID}</code> · thread <code>{threadId ?? "new"}</code>{" "}
          {/* A null threadId unbinds the hook; the next submit creates a fresh thread. */}
          <button type="button" onClick={() => { sessionStorage.removeItem("threadId"); setThreadId(null); }}>
            New thread
          </button>
        </p>
      </header>

      <ol className="messages" data-testid="messages">
        {stream.messages.map((m) => (
          <li key={m.id} className={m.type}>
            <b>{m.type}</b>
            {/* React escapes this text, so model output cannot inject HTML. */}
            <span>{m.text || (m.tool_calls?.length ? `calls ${m.tool_calls.map((c) => c.name).join(", ")}` : "")}</span>
          </li>
        ))}
      </ol>

      {stream.error ? <p className="error">{String(stream.error)}</p> : null}

      <form onSubmit={send}>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about the weather, or to add two numbers"
          aria-label="Message"
        />
        <button type="submit" disabled={stream.isLoading}>
          {stream.isLoading ? "Running…" : "Send"}
        </button>
        {stream.isLoading ? (
          <button type="button" onClick={() => stream.stop()}>
            Stop
          </button>
        ) : null}
      </form>
    </main>
  );
}
