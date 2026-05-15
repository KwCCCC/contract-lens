export function SimilarCasesList({ cases }: { cases: string[] }) {
  if (cases.length === 0) return null;
  return (
    <p data-testid="similar-cases" className="text-xs text-ink-500 italic mt-2">
      유사 판례: {cases.join(", ")}
    </p>
  );
}
