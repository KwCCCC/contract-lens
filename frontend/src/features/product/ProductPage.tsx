import { useReveal } from "@/lib/useReveal";

import { PipelineStep } from "./PipelineStep";
import { PipelineSteps } from "./PipelineSteps";
import { ProductFooter } from "./ProductFooter";
import { ProductHero } from "./ProductHero";
import { AnalyzeLoopFigure } from "./figures/AnalyzeLoopFigure";
import { AnalyzeScreenFigure } from "./figures/AnalyzeScreenFigure";
import { DocumentParseFigure } from "./figures/DocumentParseFigure";
import { ExtractionFigure } from "./figures/ExtractionFigure";
import { ReportScreenFigure } from "./figures/ReportScreenFigure";

function PipelineIntro() {
  const tag = useReveal<HTMLSpanElement>({ delay: 0 });
  const h2 = useReveal<HTMLHeadingElement>({ delay: 80 });
  const sub = useReveal<HTMLParagraphElement>({ delay: 160 });
  return (
    <section
      data-testid="product-pipeline-intro"
      className="text-center pt-12 pb-2"
    >
      <span
        ref={tag.ref}
        className={`${tag.className} text-[10px] font-bold tracking-[0.1em] uppercase text-cta-500`}
        style={tag.style}
        data-reveal={tag["data-reveal"]}
      >
        작동 원리
      </span>
      <h2
        ref={h2.ref}
        className={`${h2.className} text-[24px] sm:text-[26px] font-extrabold tracking-[-0.025em] text-ink-900 mt-2.5 mb-1.5 break-keep`}
        style={h2.style}
        data-reveal={h2["data-reveal"]}
      >
        업로드부터 리포트까지, 4단계
      </h2>
      <p
        ref={sub.ref}
        className={`${sub.className} text-[13px] text-ink-500`}
        style={sub.style}
        data-reveal={sub["data-reveal"]}
      >
        각 단계가 화면에 그대로 펼쳐집니다. 숨겨진 처리는 없습니다.
      </p>
    </section>
  );
}

export function ProductPage() {
  return (
    <main className="relative bg-paper" data-testid="page-product">
      <div className="max-w-5xl mx-auto px-6">
        <ProductHero figure={<AnalyzeLoopFigure />} />
        <PipelineIntro />
        <PipelineSteps>
          <PipelineStep
            n={1}
            side="left"
            badge="Upstage Document Parse"
            title="문서 읽기"
            body="한국 계약서의 표·도장·손글씨 특약·다중 페이지 구조를 보존하며 파싱합니다. 페이지 레이아웃과 조항 경계를 인식해 분석 단위를 만듭니다."
            figure={<DocumentParseFigure />}
          />
          <PipelineStep
            n={2}
            side="right"
            badge="Upstage Information Extract"
            title="항목 추출"
            body="계약 종류별 스키마로 임대인·임차인·보증금·갱신·위약금·관할법원 같은 핵심 항목을 정형 데이터로 뽑습니다. 개인정보는 가린 뒤 분석하고, 리포트 생성 시 복원합니다."
            figure={<ExtractionFigure />}
          />
          <PipelineStep
            n={3}
            side="left"
            badge="Solar Pro 3 · RAG"
            title="표준·판례 대조"
            body="4개 에이전트가 행동·판단·검증·개선 loop으로 조항을 함께 검토합니다. RAG로 표준계약서·판례·통계·법령 근거를 모으고, 검증 에이전트가 단정적 표현을 잡아 재작성합니다."
            figure={<AnalyzeScreenFigure />}
          />
          <PipelineStep
            n={4}
            side="right"
            badge="Solar Pro 3"
            title="리포트 정리"
            body="검토 결과를 위험도별로 정렬하고, 내 계약서·표준·판례·통계를 4단으로 비교한 리포트를 한국어 해설과 함께 조립합니다. 위법 판단은 하지 않고 비교 사실만 제시합니다."
            figure={<ReportScreenFigure />}
          />
        </PipelineSteps>
        <ProductFooter />
      </div>
    </main>
  );
}
