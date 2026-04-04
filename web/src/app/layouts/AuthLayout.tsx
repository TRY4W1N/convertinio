import { Outlet } from "react-router-dom";

import { APP_NAME } from "@/shared/config/constants";

export function AuthLayout() {
  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden px-6 py-10">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_top,_rgba(14,116,144,0.16),transparent_32%),linear-gradient(180deg,rgba(255,255,255,0.3),transparent_18%)]" />
      <div className="relative z-10 w-full max-w-md space-y-6">
        <div className="space-y-2 text-center">
          <p className="text-sm uppercase tracking-[0.28em] text-text-muted">
            {APP_NAME}
          </p>
          <h1 className="text-3xl font-semibold tracking-tight text-text-primary">
            Рабочее пространство для видеообработки
          </h1>
        </div>
        <Outlet />
      </div>
    </main>
  );
}
