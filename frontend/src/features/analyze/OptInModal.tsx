import { useState } from "react";
import { ArrowRight, ShieldCheck } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { cn } from "@/lib/utils";

export interface OptInModalProps {
  fileName: string;
  completedAt: Date;
  onAnswer: (value: boolean) => void;
  pending: boolean;
}

type Choice = "keep" | "discard";

function formatDateTime(d: Date): string {
  const pad = (n: number) => n.toString().padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

interface OptionCardProps {
  value: Choice;
  head: string;
  description: React.ReactNode;
  selected: boolean;
  disabled: boolean;
  onSelect: (value: Choice) => void;
}

function OptionCard({ value, head, description, selected, disabled, onSelect }: OptionCardProps) {
  return (
    <button
      type="button"
      role="radio"
      aria-checked={selected}
      disabled={disabled}
      onClick={() => onSelect(value)}
      className={cn(
        "group grid w-full grid-cols-[18px_1fr] items-start gap-3 rounded-lg border p-4 text-left transition",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2",
        selected
          ? "border-primary bg-white shadow-[0_0_0_3px_rgba(30,64,175,0.08)]"
          : "border-slate-200 bg-slate-50 hover:border-slate-300 hover:bg-white",
        disabled && "cursor-not-allowed opacity-60",
      )}
    >
      <span
        aria-hidden="true"
        className={cn(
          "relative mt-0.5 h-[18px] w-[18px] flex-shrink-0 rounded-full border-[1.5px] transition",
          selected ? "border-primary bg-primary" : "border-slate-300 bg-white group-hover:border-slate-500",
        )}
      >
        {selected ? <span className="absolute inset-[4px] rounded-full bg-white" /> : null}
      </span>
      <span className="grid min-w-0 gap-1">
        <span className="text-sm font-semibold tracking-tight text-slate-900">{head}</span>
        <span className="text-[12.5px] leading-[1.55] text-slate-700">{description}</span>
      </span>
    </button>
  );
}

export function OptInModal({ fileName, completedAt, onAnswer, pending }: OptInModalProps) {
  const [choice, setChoice] = useState<Choice | null>(null);
  const canSubmit = choice !== null && !pending;

  function submit() {
    if (choice === null) return;
    onAnswer(choice === "keep");
  }

  return (
    <Dialog open>
      <DialogContent
        className="max-w-md gap-0 p-6 [&>button.absolute]:hidden"
        onPointerDownOutside={(e) => e.preventDefault()}
        onEscapeKeyDown={(e) => e.preventDefault()}
      >
        <DialogTitle className="text-[17px] font-semibold tracking-tight">
          분석 결과를 저장할까요?
        </DialogTitle>
        <div className="mt-1.5 text-[13px] text-slate-700">
          <span className="font-semibold text-slate-900">{fileName}</span>
          <span className="mx-1.5 text-slate-300">·</span>
          <span className="tabular-nums text-slate-500">
            {formatDateTime(completedAt)} 분석 완료
          </span>
        </div>

        <DialogDescription asChild>
          <div className="mt-3.5 grid grid-cols-[16px_1fr] items-start gap-2.5 rounded-lg border border-slate-200 bg-slate-100 p-2.5 text-[12px] leading-[1.55] text-slate-700">
            <ShieldCheck className="mt-px h-[14px] w-[14px] text-slate-500" aria-hidden="true" />
            <span>
              <strong className="font-semibold text-slate-900">
                이름·연락처·주소·계좌
              </strong>{" "}
              등 개인을 특정할 수 있는 정보는 두 경우 모두 자동 제거된 뒤 처리됩니다.
            </span>
          </div>
        </DialogDescription>

        <div role="radiogroup" aria-label="분석 결과 저장 여부" className="mt-4 grid gap-2.5">
          <OptionCard
            value="keep"
            head="저장하고 보기"
            description={
              <>
                마스크본을 <span className="font-medium text-slate-900">7일 보존</span>해
                URL 공유·새로고침이 가능합니다. 익명 통계는 비슷한 처지 근로자들의 권익
                개선 자료로 쓰입니다.
              </>
            }
            selected={choice === "keep"}
            disabled={pending}
            onSelect={setChoice}
          />
          <OptionCard
            value="discard"
            head="이번만 보기"
            description={
              <>
                화면을 떠나면 <span className="font-medium text-slate-900">즉시 폐기</span>
                됩니다. 새로고침·뒤로가기 시 복원할 수 없고 통계에도 반영되지 않습니다.
              </>
            }
            selected={choice === "discard"}
            disabled={pending}
            onSelect={setChoice}
          />
        </div>

        <div className="mt-4 flex justify-end">
          <Button
            onClick={submit}
            disabled={!canSubmit}
            className="group h-[38px] gap-2 px-[18px]"
          >
            진행
            <ArrowRight
              className="h-[14px] w-[14px] transition-transform group-hover:translate-x-0.5"
              aria-hidden="true"
            />
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
