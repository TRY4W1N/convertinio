import type { SelectHTMLAttributes } from "react";

import { cn } from "@/shared/lib/cn";

type SelectProps = SelectHTMLAttributes<HTMLSelectElement>;

export function Select({ className, ...props }: SelectProps) {
  return (
    <select
      className={cn(
        "h-11 w-full rounded-2xl border border-border bg-surface px-4 text-sm text-text-primary outline-none",
        className,
      )}
      {...props}
    />
  );
}
