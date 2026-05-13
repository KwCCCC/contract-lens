import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { cn } from "@/lib/utils";

export interface OptInModalProps {
  fileName: string;
  completedAt: Date;
  onAnswer: (value: boolean) => void;
  pending: boolean;
}

function formatDateTime(d: Date): string {
  const pad = (n: number) => n.toString().padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

interface OptionExplainerProps {
  label: string;
  description: string;
  tone?: "warning";
}

function OptionExplainer({ label, description, tone }: OptionExplainerProps) {
  return (
    <div
      className={cn(
        "rounded-md border p-3",
        tone === "warning" ? "bg-amber-50/50 border-amber-100" : "bg-slate-50 border-slate-200",
      )}
    >
      <div
        className={cn(
          "font-semibold text-sm",
          tone === "warning" ? "text-amber-700" : "text-slate-900",
        )}
      >
        {label}
      </div>
      <p className="text-xs text-slate-700 mt-1 leading-5">{description}</p>
    </div>
  );
}

export function OptInModal({ fileName, completedAt, onAnswer, pending }: OptInModalProps) {
  return (
    <Dialog open>
      <DialogContent
        className="max-w-md"
        onPointerDownOutside={(e) => e.preventDefault()}
        onEscapeKeyDown={(e) => e.preventDefault()}
      >
        <DialogHeader>
          <DialogTitle>분석 결과를 저장할까요?</DialogTitle>
          <DialogDescription asChild>
            <div>
              <span className="block text-slate-700 mt-2">
                파일: <strong>{fileName}</strong>
              </span>
              <span className="block text-slate-500 text-xs mt-1">
                분석 완료: {formatDateTime(completedAt)}
              </span>
            </div>
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-3 text-sm text-slate-700 mt-2">
          <OptionExplainer
            label="저장하고 보기"
            description="masked 분석 결과 7일 보존 + 익명 통계 영구 집계. URL 공유·새로고침 가능."
          />
          <OptionExplainer
            label="저장 안 함 (이번만 보기)"
            description="분석 결과는 화면을 떠나면 즉시 폐기됩니다. 새로고침·뒤로가기 시 복원 불가."
            tone="warning"
          />
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={() => onAnswer(false)} disabled={pending}>
            저장 안 함
          </Button>
          <Button onClick={() => onAnswer(true)} disabled={pending}>
            저장하고 보기
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
