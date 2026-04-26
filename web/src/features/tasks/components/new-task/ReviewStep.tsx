import { Button } from "@/shared/ui/Button";
import { SectionPanel } from "@/shared/ui/SectionPanel";
import { SummaryList } from "@/shared/ui/SummaryList";

type ReviewItem = {
  label: string;
  value: string;
};

type ReviewStepProps = {
  draftTaskId: string | null;
  isReadyError: boolean;
  isReadyPending: boolean;
  onReady: (taskId: string) => void;
  reviewItems: ReviewItem[];
};

export function ReviewStep({
  draftTaskId,
  isReadyError,
  isReadyPending,
  onReady,
  reviewItems,
}: ReviewStepProps) {
  return (
    <SectionPanel
      description="Проверьте итоговую конфигурацию перед отправкой в очередь."
      title="Шаг 4. Проверка и отправка"
    >
      <div className="space-y-6">
        <SummaryList items={reviewItems} />
        <Button
          disabled={isReadyPending || !draftTaskId}
          onClick={() => {
            if (draftTaskId) {
              onReady(draftTaskId);
            }
          }}
        >
          {isReadyPending ? "Отправляем..." : "Отправить в обработку"}
        </Button>
        {isReadyError ? (
          <div className="rounded-2xl bg-error/10 px-4 py-3 text-sm text-error">
            Не удалось отправить задачу в обработку.
          </div>
        ) : null}
      </div>
    </SectionPanel>
  );
}
