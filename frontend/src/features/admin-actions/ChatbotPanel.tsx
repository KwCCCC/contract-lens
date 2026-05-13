import { useState } from "react";
import { useChatbot } from "./useChatbot";
import { useActiveDispatch } from "./useActiveDispatch";

function parseBotContent(content: string): { body: string; sources: string[] } {
  const re = /\[출처:\s*([^\]]+)\]/g;
  const sources: string[] = [];
  const body = content
    .replace(re, (_, s: string) => {
      sources.push(s.trim());
      return "";
    })
    .replace(/\s+/g, " ")
    .trim();
  return { body, sources };
}

function ChatbotMessage({ role, content }: { role: "user" | "bot"; content: string }) {
  if (role === "user") {
    return (
      <div className="ml-auto max-w-[80%] bg-cta-500 text-white text-sm px-3 py-2 rounded-lg rounded-tr-sm">
        {content}
      </div>
    );
  }
  const parsed = parseBotContent(content);
  return (
    <div className="max-w-[90%] bg-slate-50 border border-slate-200 text-sm text-slate-800 px-3 py-2 rounded-lg rounded-tl-sm">
      <p>{parsed.body}</p>
      {parsed.sources.length > 0 && (
        <div className="flex flex-wrap gap-1 mt-2">
          {parsed.sources.map((src, i) => (
            <span
              key={i}
              className="font-mono text-[10px] uppercase tracking-wider px-2 py-0.5 bg-white border border-slate-300 rounded text-slate-700"
            >
              {src}
            </span>
          ))}
        </div>
      )}
      <p className="text-[10px] text-slate-500 mt-2">
        본 응답은 일반 법률 정보이며 개별 사안에 대한 법률 자문이 아닙니다.
      </p>
    </div>
  );
}

export function ChatbotPanel({ packageToken }: { packageToken: string }) {
  const { messages, used, limit, loading, send, setMessages } = useChatbot(packageToken);
  const [input, setInput] = useState("");

  useActiveDispatch(text => {
    setMessages(m => [...m, { role: "bot", content: text }]);
  });

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!input.trim() || used >= limit || loading) return;
    send(input);
    setInput("");
  }

  return (
    <section
      data-testid="chatbot-panel"
      className="bg-white border border-slate-200 rounded-lg flex flex-col h-[calc(100vh-160px)] sticky top-20 overflow-hidden"
    >
      <header className="px-5 py-3 border-b border-slate-200 flex items-center justify-between">
        <div>
          <p className="font-mono text-[10px] uppercase tracking-[0.24em] text-slate-500">
            SOLAR Q&A
          </p>
          <p className="text-sm font-bold text-slate-900">법률 도우미</p>
        </div>
        <span
          data-testid="chatbot-counter"
          className="font-mono text-xs tabular-nums text-slate-600"
        >
          {used} / {limit}
        </span>
      </header>
      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        {messages.map((m, i) => (
          <ChatbotMessage key={i} role={m.role} content={m.content} />
        ))}
        {loading && <p className="text-xs text-slate-500">응답 생성 중...</p>}
      </div>
      <form onSubmit={handleSubmit} className="border-t border-slate-200 p-3 flex gap-2">
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          disabled={used >= limit}
          placeholder={used >= limit ? "한도 도달" : "질문을 입력하세요"}
          className="flex-1 px-3 py-2 border border-slate-300 rounded-md text-sm focus:outline-none focus:border-cta-500"
        />
        <button
          type="submit"
          disabled={!input.trim() || used >= limit || loading}
          className="px-4 py-2 bg-cta-500 hover:bg-cta-600 disabled:bg-slate-300 text-white text-sm font-semibold rounded-md transition-colors"
        >
          보내기
        </button>
      </form>
    </section>
  );
}
