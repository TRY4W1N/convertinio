import { Link } from "react-router-dom";

import type { TaskListItem } from "@/shared/api/contracts";
import { Card } from "@/shared/ui/Card";
import { StatusBadge } from "@/shared/ui/StatusBadge";
import { formatDateTime, formatTaskTypeLabel } from "@/shared/lib/format";

type TaskRowProps = {
  task: TaskListItem;
};

export function TaskRow({ task }: TaskRowProps) {
  return (
    <Card className="p-5 transition hover:-translate-y-0.5 hover:border-accent/30">
      <Link className="block space-y-4" to={`/task/${task.id}`}>
        <div className="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
          <div className="space-y-2">
            <p className="text-xs uppercase tracking-[0.28em] text-text-muted">
              Задача
            </p>
            <div className="space-y-1">
              <h3 className="text-lg font-semibold text-text-primary">
                {formatTaskTypeLabel(task.type)}
              </h3>
              <p className="break-all text-sm text-text-secondary">{task.id}</p>
            </div>
          </div>
          <StatusBadge status={task.status} />
        </div>
        <div className="grid gap-3 text-sm text-text-secondary md:grid-cols-2">
          <p>Создана: {formatDateTime(task.created_at)}</p>
          <p>Обновлена: {formatDateTime(task.updated_at)}</p>
        </div>
        {task.error || task.msg ? (
          <div className="rounded-2xl bg-surface-elevated p-4 text-sm text-text-secondary">
            {task.error ? `Ошибка: ${task.error}` : `Сообщение: ${task.msg}`}
          </div>
        ) : null}
      </Link>
    </Card>
  );
}
