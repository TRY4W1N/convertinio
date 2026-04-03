import { Link } from "react-router-dom";

import { Panel } from "@/shared/ui/Panel";

export function NotFoundPage() {
  return (
    <main className="flex min-h-screen items-center justify-center px-6 py-10">
      <Panel className="w-full max-w-xl p-8 text-center md:p-10">
        <p className="text-sm uppercase tracking-[0.28em] text-muted">404</p>
        <h1 className="mt-4 text-3xl font-semibold text-foreground">
          Такой страницы пока нет
        </h1>
        <p className="mt-4 text-base leading-7 text-muted">
          Nginx уже умеет отдавать SPA entrypoint, поэтому прямые переходы на
          клиентские роуты не будут ломаться после refresh.
        </p>
        <Link
          className="mt-8 inline-flex rounded-full bg-accent px-5 py-3 text-sm font-medium text-white transition hover:bg-accent-strong"
          to="/"
        >
          Вернуться на главную
        </Link>
      </Panel>
    </main>
  );
}
