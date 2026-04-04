import { cn } from "@/shared/lib/cn";
import { formatTaskStatusLabel } from "@/shared/lib/format";

type StatusBadgeProps = {
  status: string;
};

const statusClasses: Record<string, string> = {
  CREATED: "bg-info/12 text-info ring-info/20",
  READY_TO_QUEUE: "bg-info/12 text-info ring-info/20",
  IN_QUEUE: "bg-warning/12 text-warning ring-warning/20",
  PROCESSING: "bg-warning/12 text-warning ring-warning/20",
  SUCCESS: "bg-success/12 text-success ring-success/20",
  ERROR: "bg-error/12 text-error ring-error/20",
  REJECT: "bg-error/12 text-error ring-error/20",
};

export function StatusBadge({ status }: StatusBadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-3 py-1 text-xs font-semibold ring-1",
        statusClasses[status] ??
          "bg-surface-elevated text-text-primary ring-border",
      )}
    >
      {formatTaskStatusLabel(status)}
    </span>
  );
}
