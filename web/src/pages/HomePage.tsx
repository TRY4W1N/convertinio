import { Link } from "react-router-dom";

import { BrandMark } from "@/shared/ui/BrandMark";
import { Panel } from "@/shared/ui/Panel";

export function HomePage() {
  return (
    <main className="flex min-h-screen items-center justify-center px-6 py-10">
      <Panel className="w-full max-w-5xl overflow-hidden">
        <div className="grid gap-10 p-8 md:grid-cols-[1.2fr_0.8fr] md:p-12">
          <section className="space-y-6">
            <BrandMark />
            <div className="space-y-4">
              <p className="text-sm uppercase tracking-[0.28em] text-muted">
                Web bootstrap
              </p>
              <h1 className="max-w-2xl text-4xl font-semibold leading-tight text-foreground md:text-6xl">
                Hello world для будущего frontend-приложения Convertinio.
              </h1>
              <p className="max-w-xl text-base leading-7 text-muted md:text-lg">
                Базовый React/Vite/Tailwind-контур поднят отдельно в
                <code className="mx-1 rounded bg-black/5 px-2 py-1 text-sm dark:bg-white/10">
                  web/
                </code>
                и готов к следующему этапу: auth, список задач, typed forms и
                интеграция с API.
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <span className="rounded-full border border-border/80 bg-surface px-4 py-2 text-sm text-foreground">
                React 19
              </span>
              <span className="rounded-full border border-border/80 bg-surface px-4 py-2 text-sm text-foreground">
                TypeScript
              </span>
              <span className="rounded-full border border-border/80 bg-surface px-4 py-2 text-sm text-foreground">
                Vite + Tailwind
              </span>
            </div>
          </section>

          <section className="flex flex-col gap-4 rounded-[2rem] border border-border/70 bg-slate-950 p-6 text-slate-50">
            <div className="space-y-2">
              <p className="text-sm uppercase tracking-[0.28em] text-cyan-300">
                Next
              </p>
              <h2 className="text-2xl font-semibold">Что уже готово</h2>
            </div>
            <ul className="space-y-3 text-sm leading-6 text-slate-200">
              <li>Отдельный build pipeline и Docker image для `web`.</li>
              <li>SPA routing и nginx fallback для прямых переходов.</li>
              <li>Dev proxy на `/api` и `/openapi.json` через Vite.</li>
              <li>Базовые lint, format, typecheck и Vitest smoke tests.</li>
            </ul>
            <div className="mt-auto rounded-2xl border border-white/10 bg-white/5 p-4 text-sm text-slate-300">
              Следующий UI будет жить на routes вроде{" "}
              <Link
                className="text-cyan-300 underline-offset-4 hover:underline"
                to="/"
              >
                /app/tasks
              </Link>
              , но текущий шаг сознательно ограничен hello-world scaffold.
            </div>
          </section>
        </div>
      </Panel>
    </main>
  );
}
