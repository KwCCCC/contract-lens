import { Link, useLocation, useNavigate } from "react-router-dom";

import { BrandMark } from "./BrandMark";

const NAV_ITEMS = [
  { to: "/", label: "홈", isActive: (p: string) => p === "/" },
  {
    to: "/product",
    label: "제품 소개",
    isActive: (p: string) => p.startsWith("/product"),
  },
  {
    to: "/admin",
    label: "관리자",
    isActive: (p: string) => p.startsWith("/admin"),
  },
];

export function Header() {
  const navigate = useNavigate();
  const { pathname } = useLocation();

  return (
    <header
      data-testid="app-header"
      className="sticky top-0 z-40 border-b border-ink-100 bg-paper/90 backdrop-blur-sm"
    >
      <div className="max-w-5xl mx-auto px-6 h-[68px] flex items-center justify-between">
        <button
          type="button"
          onClick={() => navigate("/")}
          aria-label="홈으로 이동"
          className="group flex items-center gap-3"
        >
          <BrandMark className="h-[38px] w-[38px] shrink-0" />
          <span className="text-[18px] font-extrabold text-ink-900 tracking-[-0.018em] leading-none">
            계약돋보기
          </span>
        </button>

        <nav className="flex gap-0.5 rounded-full bg-ink-100/55 p-1">
          {NAV_ITEMS.map((item) => {
            const active = item.isActive(pathname);
            return (
              <Link
                key={item.to}
                to={item.to}
                aria-current={active ? "page" : undefined}
                className={`rounded-full px-3.5 py-1.5 text-[12.5px] font-medium transition-colors ${
                  active
                    ? "bg-white text-ink-900 shadow-[0_1px_2px_hsl(var(--ink-900)/0.06),0_0_0_1px_hsl(var(--ink-100))]"
                    : "text-ink-500 hover:text-ink-900"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
      </div>
    </header>
  );
}
