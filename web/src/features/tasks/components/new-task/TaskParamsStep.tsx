import type { UseFormReturn } from "react-hook-form";

import {
  compressLevelOptions,
  videoFormatOptions,
} from "@/features/tasks/config/task-config";
import type { TaskWizardFormValues } from "@/features/tasks/schemas/task-form";
import type { TaskType } from "@/shared/api/contracts";
import { formatTaskTypeLabel } from "@/shared/lib/format";
import { FieldError } from "@/shared/ui/FieldError";
import { Input } from "@/shared/ui/Input";
import { SectionPanel } from "@/shared/ui/SectionPanel";
import { Select } from "@/shared/ui/Select";

type TaskParamsStepProps = {
  form: UseFormReturn<TaskWizardFormValues>;
  isLocked: boolean;
  selectedTaskType: TaskType;
};

export function TaskParamsStep({
  form,
  isLocked,
  selectedTaskType,
}: TaskParamsStepProps) {
  return (
    <SectionPanel
      description="Заполните параметры перед переходом к загрузке файлов."
      title="Шаг 2. Параметры"
    >
      <div className="space-y-5">
        <div className="rounded-2xl bg-surface-elevated p-4 text-sm text-text-secondary">
          Выбрано:{" "}
          <span className="font-medium">
            {formatTaskTypeLabel(selectedTaskType)}
          </span>
          {isLocked ? " · задача уже создана, параметры заблокированы" : ""}
        </div>

        {selectedTaskType === "SUBTITLING" ? (
          <label className="block space-y-2">
            <span className="text-sm font-medium text-text-primary">
              Размер шрифта
            </span>
            <Input
              disabled={isLocked}
              type="number"
              {...form.register("font_size", { valueAsNumber: true })}
            />
            <FieldError message={form.formState.errors.font_size?.message} />
          </label>
        ) : null}

        {selectedTaskType === "COMPRESSION" ? (
          <label className="block space-y-2">
            <span className="text-sm font-medium text-text-primary">
              Профиль сжатия
            </span>
            <Select disabled={isLocked} {...form.register("level")}>
              {compressLevelOptions.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </Select>
            <FieldError message={form.formState.errors.level?.message} />
          </label>
        ) : null}

        {selectedTaskType === "CONVERTATION" ? (
          <label className="block space-y-2">
            <span className="text-sm font-medium text-text-primary">
              Формат результата
            </span>
            <Select disabled={isLocked} {...form.register("to_format")}>
              {videoFormatOptions.map((option) => (
                <option key={option} value={option}>
                  {option.toUpperCase()}
                </option>
              ))}
            </Select>
            <FieldError message={form.formState.errors.to_format?.message} />
          </label>
        ) : null}

        {selectedTaskType === "VIDEO_JOINING" ? (
          <div className="rounded-2xl bg-surface-elevated p-4 text-sm leading-6 text-text-secondary">
            Дополнительные параметры не требуются. На следующем шаге загрузите
            минимум два видеофайла и соблюдайте нужный порядок.
          </div>
        ) : null}
      </div>
    </SectionPanel>
  );
}
