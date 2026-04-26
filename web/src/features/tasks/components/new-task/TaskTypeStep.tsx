import {
  activeTaskTypes,
  taskConfigs,
} from "@/features/tasks/config/task-config";
import { describeFileRules } from "@/features/tasks/lib/task-flow";
import type { TaskType } from "@/shared/api/contracts";
import { SectionPanel } from "@/shared/ui/SectionPanel";

type TaskTypeStepProps = {
  onSelect: (taskType: TaskType) => void;
  selectedTaskType: TaskType;
};

export function TaskTypeStep({
  onSelect,
  selectedTaskType,
}: TaskTypeStepProps) {
  return (
    <SectionPanel
      description="Выберите режим обработки. Недоступные сценарии помечены как «Скоро»."
      title="Шаг 1. Тип задачи"
    >
      <div className="grid gap-4 md:grid-cols-2">
        {activeTaskTypes.map((taskType) => {
          const config = taskConfigs[taskType];
          const isSelected = selectedTaskType === taskType;

          return (
            <button
              className={[
                "rounded-3xl border p-5 text-left transition",
                config.disabled
                  ? "cursor-not-allowed border-border bg-surface-elevated opacity-70"
                  : "border-border bg-surface hover:border-accent/40",
                isSelected ? "border-accent ring-2 ring-accent/20" : "",
              ].join(" ")}
              disabled={config.disabled}
              key={taskType}
              onClick={() => onSelect(taskType)}
              type="button"
            >
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <h2 className="text-lg font-semibold text-text-primary">
                    {config.title}
                  </h2>
                  {config.disabled ? (
                    <span className="rounded-full bg-warning/15 px-3 py-1 text-xs font-semibold text-warning">
                      Скоро
                    </span>
                  ) : null}
                </div>
                <p className="text-sm leading-6 text-text-secondary">
                  {config.description}
                </p>
                {!config.disabled ? (
                  <p className="text-sm font-medium text-text-muted">
                    Требуется: {describeFileRules(taskType)}
                  </p>
                ) : null}
              </div>
            </button>
          );
        })}
      </div>
    </SectionPanel>
  );
}
