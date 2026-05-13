import { Lock, MessageCircle } from "lucide-react";

type Props =
  | { mode: "locked"; onOpenPayment: () => void }
  | { mode: "unlocked"; onOpenPanel: () => void };

export function ChatbotBubble(props: Props) {
  const handleClick = () => {
    if (props.mode === "locked") {
      props.onOpenPayment();
    } else {
      props.onOpenPanel();
    }
  };

  const isLocked = props.mode === "locked";

  return (
    <div className="fixed bottom-6 right-6 z-40">
      {isLocked && (
        <div className="absolute -top-12 right-0 bg-white border border-slate-200 rounded-lg px-3 py-1.5 text-xs text-slate-700 shadow-card whitespace-nowrap">
          법률 도우미 잠금
        </div>
      )}
      <button
        data-testid="chatbot-bubble"
        onClick={handleClick}
        className={`w-14 h-14 rounded-full flex items-center justify-center shadow-card hover:shadow-cardHover transition-shadow ${
          isLocked
            ? "bg-slate-200 text-slate-500"
            : "bg-cta-500 text-white hover:bg-cta-600"
        }`}
      >
        {isLocked ? <Lock className="w-5 h-5" /> : <MessageCircle className="w-5 h-5" />}
      </button>
    </div>
  );
}
