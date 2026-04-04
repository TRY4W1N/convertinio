import type { ReactNode } from "react";

type PageHeaderProps = {
  eyebrow?: string;
  title: string;
  description: string;
  action?: ReactNode;
};

export function PageHeader({
  action,
  description,
  eyebrow,
  title,
}: PageHeaderProps) {
  return (
    <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
      <div className="space-y-3">
        {eyebrow ? (
          <p className="text-sm uppercase tracking-[0.28em] text-text-muted">
            {eyebrow}
          </p>
        ) : null}
        <div className="space-y-2">
          <h1 className="text-3xl font-semibold tracking-tight text-text-primary md:text-4xl">
            {title}
          </h1>
          <p className="max-w-2xl text-sm leading-6 text-text-secondary">
            {description}
          </p>
        </div>
      </div>
      {action}
    </div>
  );
}
