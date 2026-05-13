type Props = {
  dimensionKeys: string[];
};

export function LawyerLinkCta({ dimensionKeys }: Props) {
  return (
    <div
      data-testid="lawyer-cta"
      className="mt-3 rounded-md border border-blue-100 bg-blue-50/60 px-4 py-3 text-sm text-blue-800"
    >
      <div className="font-semibold mb-0.5">변호사 자문이 필요한 조항</div>
      <p className="text-xs text-slate-600">
        제휴 변호사 자문 받기 →
        {dimensionKeys.length > 0 && (
          <span className="ml-2 text-slate-500">
            (관련 dimension: {dimensionKeys.join(", ")})
          </span>
        )}
      </p>
    </div>
  );
}
