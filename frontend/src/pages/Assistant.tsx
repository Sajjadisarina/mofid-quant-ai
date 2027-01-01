import { useEffect, useRef, useState } from "react";
import { API } from "../config";

type Message = { role: "user" | "assistant"; content: string };

const examples = ["ریسک فولاد چقدر است؟", "فولاد و خودرو را مقایسه کن", "امروز در بازار چه گذشت؟"];

export default function Assistant() {
  // the chat is kept until the browser tab is closed
  const [messages, setMessages] = useState<Message[]>(() =>
    JSON.parse(sessionStorage.getItem("chat") ?? "[]")
  );
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    sessionStorage.setItem("chat", JSON.stringify(messages));
  }, [messages]);

  // scroll to the newest message
  useEffect(() => {
    if (messages.length > 0) bottom.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [messages, loading]);

  async function send(question: string) {
    if (!question.trim() || loading) return;
    const next: Message[] = [...messages, { role: "user", content: question }];
    setMessages(next);
    setText("");
    setError("");
    setLoading(true);
    try {
      const res = await fetch(`${API}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: next }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail ?? "Server status " + res.status);
      setMessages([...next, { role: "assistant", content: data.reply }]);
    } catch (err) {
      setError("خطا: " + (err as Error).message);
    }
    setLoading(false);
  }

  return (
    <div className="mx-auto flex h-[70vh] max-w-3xl flex-col gap-4">
      {messages.length > 0 && (
        <button onClick={() => { setMessages([]); setError(""); }} disabled={loading} className="self-start rounded-full border border-line px-4 py-1 text-sm text-muted hover:border-brand disabled:opacity-50">
          + گفت‌وگوی جدید
        </button>
      )}
      <div className="flex-1 space-y-4 overflow-y-auto px-1">
        {messages.length === 0 && (
          <div className="flex h-full flex-col items-center justify-center gap-4 text-center">
            <div className="flex h-16 w-16 items-center justify-center rounded-full border border-ai text-3xl text-ai">✦</div>
            <h1 className="text-2xl font-bold">چطور کمکت کنم؟</h1>
            <p className="text-muted">درباره‌ی نمادها، بازار یا هر موضوع دیگری بپرس.</p>
            <div className="flex flex-wrap justify-center gap-2">
              {examples.map((q) => (
                <button key={q} onClick={() => send(q)} className="rounded-full border border-line bg-card px-4 py-2 text-sm hover:border-brand">
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, i) => (
          <div key={i} className={m.role === "user" ? "flex justify-start" : "flex justify-end"}>
            <div
              className={`max-w-[85%] whitespace-pre-wrap break-words rounded-2xl px-4 py-3 leading-8 ${
                m.role === "user" ? "bg-brand text-page" : "border border-line bg-card"
              }`}
            >
              {/* turn web addresses into links */}
              {m.content.split(/(https?:\/\/\S+)/).map((part, j) =>
                part.startsWith("http") ? (
                  <a key={j} href={part} target="_blank" rel="noreferrer" dir="ltr" className="block truncate text-sm text-brand underline">
                    {part}
                  </a>
                ) : (
                  part
                )
              )}
            </div>
          </div>
        ))}

        {loading && <p className="animate-pulse text-ai">✦ در حال فکر کردن...</p>}
        {error && <p className="text-down">{error}</p>}
        <div ref={bottom} />
      </div>

      <div className="flex gap-2 rounded-2xl border border-line bg-card p-2">
        <input
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send(text)}
          placeholder="سؤالت را بنویس..."
          className="flex-1 bg-transparent px-3 outline-none"
        />
        <button onClick={() => send(text)} disabled={loading} className="rounded-xl bg-brand px-6 py-2 font-bold text-page disabled:opacity-50">
          ارسال
        </button>
      </div>
    </div>
  );
}