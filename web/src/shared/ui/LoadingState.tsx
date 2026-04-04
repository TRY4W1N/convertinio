import { Card } from "@/shared/ui/Card";

type LoadingStateProps = {
  description?: string;
};

export function LoadingState({
  description = "Подготавливаем данные и состояние экрана.",
}: LoadingStateProps) {
  return (
    <Card className="p-8 md:p-10">
      <div className="space-y-4">
        <div className="h-2 w-24 animate-pulse rounded-full bg-accent/50" />
        <div className="space-y-2">
          <p className="text-sm uppercase tracking-[0.28em] text-text-muted">
            Загрузка
          </p>
          <div className="h-7 w-52 animate-pulse rounded-full bg-surface-elevated" />
          <div className="h-4 w-full max-w-lg animate-pulse rounded-full bg-surface-elevated" />
          <div className="h-4 w-3/4 max-w-md animate-pulse rounded-full bg-surface-elevated" />
        </div>
        <p className="text-sm text-text-secondary">{description}</p>
      </div>
    </Card>
  );
}
