import { useState } from "react";

type Msg = { role: "user" | "bot"; content: string };

const API_BASE = import.meta.env.VITE_API_BASE ?? "";

export function useChatbot(packageToken: string) {
  const [messages, setMessages] = useState<Msg[]>([]);
  const [used, setUsed] = useState(0);
  const [limit, setLimit] = useState(50);
  const [loading, setLoading] = useState(false);

  async function send(text: string) {
    setMessages(m => [...m, { role: "user", content: text }]);
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/v1/chatbot/messages`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ package_token: packageToken, message: text }),
      });
      const body = await res.json();
      if (!res.ok) {
        const errMsg =
          body?.detail?.code === "message_limit_reached"
            ? "메시지 한도에 도달했습니다."
            : body?.detail?.code === "invalid_package_token"
            ? "패키지 토큰이 유효하지 않습니다."
            : "응답을 받지 못했습니다.";
        setMessages(m => [...m, { role: "bot", content: errMsg }]);
      } else {
        setMessages(m => [...m, { role: "bot", content: body.content }]);
        setUsed(body.used);
        setLimit(body.limit);
      }
    } catch {
      setMessages(m => [...m, { role: "bot", content: "네트워크 오류가 발생했습니다." }]);
    } finally {
      setLoading(false);
    }
  }

  return { messages, used, limit, loading, send, setMessages };
}
