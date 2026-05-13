import { useParams } from "react-router-dom";

export function AnalyzePage() {
  const { jobId } = useParams<{ jobId: string }>();
  return (
    <section data-testid="page-analyze">
      <h2>분석 진행</h2>
      <p data-testid="analyze-job-id">{jobId ?? ""}</p>
    </section>
  );
}
