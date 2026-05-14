import { useReveal } from "@/lib/useReveal";

export function ProductFooter() {
  const l1 = useReveal<HTMLDivElement>({ delay: 0 });
  const l2 = useReveal<HTMLDivElement>({ delay: 100 });
  const l3 = useReveal<HTMLParagraphElement>({ delay: 180 });
  return (
    <footer
      data-testid="product-footer"
      className="border-t border-ink-100 pt-14 pb-20 text-[12.5px] text-ink-500 flex flex-col gap-2"
    >
      <div
        ref={l1.ref}
        className={l1.className}
        style={l1.style}
        data-reveal={l1["data-reveal"]}
      >
        <strong className="text-ink-900 font-bold">계약돋보기</strong> · 연고전
        AI 해커톤 Business Track
      </div>
      <div
        ref={l2.ref}
        className={l2.className}
        style={l2.style}
        data-reveal={l2["data-reveal"]}
      >
        위탁 고지 · Upstage AI · 자동 폐기
      </div>
      <p
        ref={l3.ref}
        className={`${l3.className} text-[11px] font-mono leading-relaxed text-ink-300 max-w-md break-keep mt-2`}
        style={l3.style}
        data-reveal={l3["data-reveal"]}
      >
        ※ 본 서비스는 비교 사실만 제공합니다. 위법 여부 판단은 변호사법 §109 에
        따라 하지 않으며, 구체적 사안은 변호사 자문이 필요합니다.
      </p>
    </footer>
  );
}
