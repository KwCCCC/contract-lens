import { useParams } from "react-router-dom";

export function ReportPage() {
  const { reportId } = useParams<{ reportId: string }>();
  return (
    <section data-testid="page-report">
      <h2>분석 리포트</h2>
      <p data-testid="report-id">{reportId ?? ""}</p>
    </section>
  );
}
