import { useNavigate } from "react-router-dom";

export function Header() {
  const navigate = useNavigate();
  return (
    <header data-testid="app-header">
      <button
        type="button"
        onClick={() => navigate("/")}
        aria-label="홈으로 이동"
      >
        계약돋보기
      </button>
    </header>
  );
}
