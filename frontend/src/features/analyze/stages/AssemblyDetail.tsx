import { Subtrail } from "../Subtrail";

export function AssemblyDetail() {
  return (
    <div data-testid="stage-detail-assembling">
      <div className="flex items-baseline gap-1.5 mb-0.5">
        <span className="text-[12.5px] font-bold text-ink-700">
          12개 조항의 검토 결과를 조립
        </span>
        <span className="text-[9.5px] font-medium text-ink-400">Solar Pro 3</span>
      </div>
      <p className="text-[11px] text-ink-500 mt-0.5 mb-3">
        12개 조항의 검토 결과를 위험도순으로 묶고 한국어 해설을 답니다.
      </p>

      <Subtrail
        items={[
          { label: "위험도별 조항 정렬", meta: "확인 필요 2", status: "done" },
          { label: "표준·판례·통계 비교 구성", status: "done" },
          { label: "한국어 해설 생성 중", meta: "9 / 12", status: "running" },
        ]}
      />
    </div>
  );
}
