import type { PropsWithChildren, ReactNode } from "react";

import { Card } from "@/shared/ui/Card";

type SectionPanelProps = PropsWithChildren<{
  title: string;
  description?: string;
  action?: ReactNode;
}>;

export function SectionPanel({
  action,
  children,
  description,
  title,
}: SectionPanelProps) {
  return (
    <Card className="p-6 md:p-7">
      <div className="mb-5 flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
        <div className="space-y-1">
          <h2 className="text-xl font-semibold text-text-primary">{title}</h2>
          {description ? (
            <p className="text-sm leading-6 text-text-secondary">
              {description}
            </p>
          ) : null}
        </div>
        {action}
      </div>
      {children}
    </Card>
  );
}
