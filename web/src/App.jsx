import { useEffect, useRef, useState } from "react";

const EXAMPLES = [
  "How much is the 300 Mbps plan?",
  "What does a blinking red LOS light mean?",
  "Can I pay my bill in cash?",
  "Do you have mobile SIM plans?",
];

// Built into Chrome and Edge; missing or unreliable in some other browsers.
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;

const VOICE_ERRORS = {
  "not-allowed": "Microphone is blocked. Allow it in your browser settings.",
  "no-speech": "I didn't hear anything. Please try again.",
  "audio-capture": "No microphone found.",
};

const LABELS = {
  answered: "Answered from help centre",
  partial: "Partly answered",
  not_covered: "Not in help centre",
  refused: "Can't do that",
};

function Message({ message }) {
  return (
    <div className={`row ${message.from}`}>
      <div className="bubble">
        {message.status && <span className={`badge ${message.status}`}>{LABELS[message.status]}</span>}
        <p>{message.text}</p>
        {message.sources?.map((source) => (
          <details key={source.id}>
            <summary>{source.id} · {source.title}</summary>
            <p>{source.body}</p>
            <small>Last updated {source.updated}</small>
          </details>
        ))}
      </div>
    </div>
  );
}

export default function App() {
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const end = useRef(null);
  const [listening, setListening] = useState(false);
  const [voiceError, setVoiceError] = useState("");
  const recognition = useRef(null);

  useEffect(() => () => recognition.current?.abort(), []);

  // Speech only fills the box, so the customer can correct it before sending.
  function toggleVoice() {
    if (listening) return recognition.current?.stop();
    const session = new Recognition();
    session.lang = "en-IN";
    session.interimResults = true;
    session.onresult = (event) => {
      const heard = Array.from(event.results, (result) => result[0].transcript).join("");
      setText(heard.slice(0, 500));
    };
    session.onerror = (event) =>
      setVoiceError(VOICE_ERRORS[event.error] || "Voice input isn't working here. Please type.");
    session.onend = () => setListening(false);
    recognition.current = session;
    setVoiceError("");
    setListening(true);
    session.start();
  }

  useEffect(() => {
    end.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  async function ask(question) {
    const clean = question.trim();
    if (!clean || busy) return;
    recognition.current?.abort(); // stop late speech results refilling the box
    setVoiceError("");
    setMessages((list) => [...list, { from: "user", text: clean }]);
    setText("");
    setBusy(true);
    let reply;
    try {
      const response = await fetch("/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: clean }),
      });
      if (!response.ok) throw new Error(response.status);
      const data = await response.json();
      reply = { from: "bot", text: data.answer, status: data.status, sources: data.sources };
    } catch {
      reply = { from: "bot", text: "Something went wrong. Please try again, or call 1800-200-4141." };
    }
    setMessages((list) => [...list, reply]);
    setBusy(false);
  }

  return (
    <main>
      <header>
        <div className="logo">H</div>
        <div>
          <h1>Hearth Fibre Help</h1>
          <p>Answers from our help centre, with sources</p>
        </div>
      </header>

      <section className="chat" aria-live="polite">
        {messages.length === 0 && (
          <div className="welcome">
            <h2>How can we help?</h2>
            <p>Ask about plans, bills, your router or your connection.</p>
            <div className="examples">
              {EXAMPLES.map((example) => (
                <button key={example} onClick={() => ask(example)}>{example}</button>
              ))}
            </div>
          </div>
        )}
        {messages.map((message, index) => <Message key={index} message={message} />)}
        {busy && <div className="row bot"><div className="bubble typing">Checking the help centre…</div></div>}
        <div ref={end} />
      </section>

      {voiceError && <p className="voice-error" role="alert">{voiceError}</p>}

      <form onSubmit={(event) => { event.preventDefault(); ask(text); }}>
        <input
          value={text}
          onChange={(event) => setText(event.target.value)}
          placeholder={listening ? "Listening…" : "Type your question"}
          aria-label="Your question"
          maxLength={500}
        />
        {Recognition && (
          <button
            type="button"
            className={listening ? "mic on" : "mic"}
            onClick={toggleVoice}
            aria-label={listening ? "Stop listening" : "Speak your question"}
            aria-pressed={listening}
          >
            {listening ? "⏹" : "🎤"}
          </button>
        )}
        <button disabled={busy || !text.trim()}>Send</button>
      </form>
    </main>
  );
}
