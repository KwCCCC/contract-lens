import { Outlet } from "react-router-dom";

import { Header } from "./Header";

export function AppShell() {
  return (
    <div style={{ fontFamily: "Pretendard, sans-serif" }}>
      <Header />
      <main>
        <Outlet />
      </main>
    </div>
  );
}
