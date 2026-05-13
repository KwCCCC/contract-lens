import { Link, useLocation, useNavigate } from "react-router-dom";

import { BrandMark } from "./BrandMark";

export function Header() {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const isAdmin = pathname.startsWith("/admin");

  return (
    <header
      data-testid="app-header"
      className="sticky top-0 z-40 bg-paper/85 backdrop-blur-sm"
    >
      <div className="max-w-5xl mx-auto px-6 h-[68px] flex items-center justify-between">
        <button
          type="button"
          onClick={() => navigate("/")}
          aria-label="홈으로 이동"
          className="group flex items-center gap-3"
        >
          <BrandMark className="h-9 w-9" />
          <span className="text-[18px] font-extrabold text-ink-900 tracking-[-0.01em] leading-none">
            계약돋보기
          </span>
        </button>

        <nav className="flex items-center gap-1 text-[13px] font-medium">
          <Link
            to="/"
            className="px-3 py-1.5 rounded-md text-ink-500 hover:text-ink-900 hover:bg-ink-100/40 transition-colors"
          >
            홈
          </Link>
          <Link
            to="/admin"
            className={`px-3 py-1.5 rounded-md transition-colors ${
              isAdmin
                ? "text-ink-900 bg-ink-100/50"
                : "text-ink-400 hover:text-ink-700 hover:bg-ink-100/30"
            }`}
          >
            관리자
          </Link>
        </nav>
      </div>
    </header>
  );
}
