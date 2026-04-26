import {
  cuttingInputStepSeconds,
  type CuttingRange,
  type CuttingRangeField,
} from "@/features/tasks/lib/video-cutting";
import { formatDurationLabel } from "@/shared/lib/format";
import { Card } from "@/shared/ui/Card";
import { FieldError } from "@/shared/ui/FieldError";
import { Input } from "@/shared/ui/Input";
import { SectionPanel } from "@/shared/ui/SectionPanel";

import { CuttingMetricGrid } from "./CuttingMetricGrid";

type CuttingRangeStepProps = {
  analysisDurationSeconds: number | null;
  cuttingInputErrors: Partial<Record<CuttingRangeField, string>>;
  cuttingInputValues: Record<CuttingRangeField, string>;
  cuttingRange: CuttingRange | null;
  formatCuttingTime: (value: number) => string;
  onInputBlur: (field: CuttingRangeField) => void;
  onInputChange: (field: CuttingRangeField, value: string) => void;
  onInputFocus: (field: CuttingRangeField) => void;
  onRangeChange: (field: CuttingRangeField, value: number) => void;
};

export function CuttingRangeStep({
  analysisDurationSeconds,
  cuttingInputErrors,
  cuttingInputValues,
  cuttingRange,
  formatCuttingTime,
  onInputBlur,
  onInputChange,
  onInputFocus,
  onRangeChange,
}: CuttingRangeStepProps) {
  return (
    <SectionPanel
      description="Выберите диапазон обрезки. При переходе на проверку диапазон будет сохранён автоматически."
      title="Шаг 3. Диапазон"
    >
      <div className="space-y-6">
        <Card className="space-y-4 p-5">
          <CuttingMetricGrid
            items={[
              {
                label: "Длительность видео",
                value:
                  analysisDurationSeconds === null
                    ? "Недоступно"
                    : formatDurationLabel(analysisDurationSeconds),
              },
              {
                label: "Начало",
                value:
                  cuttingRange === null
                    ? "Недоступно"
                    : formatCuttingTime(cuttingRange.start),
              },
              {
                label: "Конец",
                value:
                  cuttingRange === null
                    ? "Недоступно"
                    : formatCuttingTime(cuttingRange.end),
              },
              {
                label: "Длительность фрагмента",
                value:
                  cuttingRange === null
                    ? "Недоступно"
                    : formatCuttingTime(cuttingRange.end - cuttingRange.start),
              },
            ]}
          />

          <div className="space-y-4">
            <label className="block space-y-2">
              <span className="text-sm font-medium text-text-primary">
                Начало диапазона
              </span>
              <input
                className="h-2 w-full cursor-pointer appearance-none rounded-full bg-surface-elevated"
                max={analysisDurationSeconds ?? 0}
                min={0}
                onChange={(event) => {
                  onRangeChange("start", Number(event.target.value));
                }}
                step={cuttingInputStepSeconds}
                type="range"
                value={cuttingRange?.start ?? 0}
              />
            </label>

            <label className="block space-y-2">
              <span className="text-sm font-medium text-text-primary">
                Конец диапазона
              </span>
              <input
                className="h-2 w-full cursor-pointer appearance-none rounded-full bg-surface-elevated"
                max={analysisDurationSeconds ?? 0}
                min={0}
                onChange={(event) => {
                  onRangeChange("end", Number(event.target.value));
                }}
                step={cuttingInputStepSeconds}
                type="range"
                value={cuttingRange?.end ?? 0}
              />
            </label>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <label className="block space-y-2">
              <span className="text-sm font-medium text-text-primary">
                Начало
              </span>
              <Input
                inputMode="decimal"
                onBlur={() => onInputBlur("start")}
                onChange={(event) => onInputChange("start", event.target.value)}
                onFocus={() => onInputFocus("start")}
                type="text"
                value={cuttingInputValues.start}
              />
              <FieldError message={cuttingInputErrors.start} />
            </label>
            <label className="block space-y-2">
              <span className="text-sm font-medium text-text-primary">
                Конец
              </span>
              <Input
                inputMode="decimal"
                onBlur={() => onInputBlur("end")}
                onChange={(event) => onInputChange("end", event.target.value)}
                onFocus={() => onInputFocus("end")}
                type="text"
                value={cuttingInputValues.end}
              />
              <FieldError message={cuttingInputErrors.end} />
            </label>
          </div>
        </Card>
      </div>
    </SectionPanel>
  );
}
