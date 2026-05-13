import { Outlet } from "react-router-dom";

import { Header } from "./Header";

export function AppShell() {
  return (
    <div className="min-h-screen bg-paper text-ink-900 font-pretendard antialiased">
      <Header />
      <main>
        <Outlet />
      </main>
    </div>
  );
}
