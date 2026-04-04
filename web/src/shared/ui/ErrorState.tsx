import type { ReactNode } from "react";

import { Card } from "@/shared/ui/Card";

type ErrorStateProps = {
  title: string;
  description: string;
  action?: ReactNode;
};

export function ErrorState({ action, description, title }: ErrorStateProps) {
  return (
    <Card className="border-error/30 bg-error/5 p-8 md:p-10">
      <div className="space-y-3">
        <p className="text-sm uppercase tracking-[0.28em] text-error">Ошибка</p>
        <h2 className="text-2xl font-semibold text-text-primary">{title}</h2>
        <p className="text-sm leading-6 text-text-secondary">{description}</p>
        {action ? <div className="pt-2">{action}</div> : null}
      </div>
    </Card>
  );
}
