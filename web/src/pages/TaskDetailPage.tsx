import { useLocation, useParams, Navigate } from "react-router-dom";

import { useTaskFiles } from "@/features/tasks/hooks/useTaskFiles";
import { useTask } from "@/features/tasks/hooks/useTask";
import { useTaskResults } from "@/features/tasks/hooks/useTaskResults";
import type { TaskFileItem, UploadedTaskFile } from "@/shared/api/contracts";
import { isAPIError } from "@/shared/lib/errors";
import { formatDateTime, formatTaskTypeLabel } from "@/shared/lib/format";
import { ErrorState } from "@/shared/ui/ErrorState";
import { LoadingState } from "@/shared/ui/LoadingState";
import { PageHeader } from "@/shared/ui/PageHeader";
import { SectionPanel } from "@/shared/ui/SectionPanel";
import { StatusBadge } from "@/shared/ui/StatusBadge";
import { SummaryList } from "@/shared/ui/SummaryList";
import { Card } from "@/shared/ui/Card";
import { Button } from "@/shared/ui/Button";

type LocationState = {
  uploadedFiles?: UploadedTaskFile[];
};

function renderParams(params: Record<string, unknown>) {
  const items = Object.entries(params);

  if (items.length === 0) {
    return "Параметры не требуются";
  }

  return items.map(([key, value]) => `${key}: ${String(value)}`).join(", ");
}

function toTaskFileItem(file: UploadedTaskFile): TaskFileItem {
  return {
    id: file.id,
    task_id: file.task_id,
    typeof: file.typeof,
    filename: file.filename,
    created_at: file.created_at,
    updated_at: file.updated_at,
  };
}

export function TaskDetailPage() {
  const { taskId } = useParams();
  const location = useLocation();
  const resolvedTaskId = taskId ?? "";
  const taskQuery = useTask(resolvedTaskId);
  const filesQuery = useTaskFiles(resolvedTaskId);
  const resultsQuery = useTaskResults(
    resolvedTaskId,
    taskQuery.data?.status === "SUCCESS",
  );
  const optimisticFiles = (
    (location.state as LocationState | null)?.uploadedFiles ?? []
  ).map(toTaskFileItem);

  if (!taskId) {
    return <Navigate replace to="/" />;
  }

  if (taskQuery.isPending) {
    return (
      <LoadingState description="Получаем состояние задачи и решаем, нужен ли polling." />
    );
  }

  if (taskQuery.isError) {
    if (isAPIError(taskQuery.error) && taskQuery.error.status === 401) {
      return <Navigate replace to="/login" />;
    }

    if (isAPIError(taskQuery.error) && taskQuery.error.status === 404) {
      return (
        <ErrorState
          description="Задача не найдена или уже недоступна для текущей сессии."
          title="Карточка задачи не найдена"
        />
      );
    }

    return (
      <ErrorState
        description="Не удалось получить подробности по задаче."
        title="Карточка задачи недоступна"
      />
    );
  }

  if (filesQuery.isError) {
    if (isAPIError(filesQuery.error) && filesQuery.error.status === 401) {
      return <Navigate replace to="/login" />;
    }

    if (isAPIError(filesQuery.error) && filesQuery.error.status === 404) {
      return (
        <ErrorState
          description="Задача не найдена или уже недоступна для текущей сессии."
          title="Карточка задачи не найдена"
        />
      );
    }
  }

  const task = taskQuery.data;
  const visibleFiles = filesQuery.data?.items ?? optimisticFiles;

  return (
    <div className="space-y-6">
      <PageHeader
        description="Карточка собирает текущее состояние обработки, параметры и доступные результаты."
        eyebrow="Task detail"
        title={formatTaskTypeLabel(task.type)}
      />

      <Card className="p-6 md:p-8">
        <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
          <div className="space-y-2">
            <p className="text-sm uppercase tracking-[0.28em] text-text-muted">
              Task ID
            </p>
            <h2 className="break-all text-2xl font-semibold text-text-primary">
              {task.id}
            </h2>
            <p className="text-sm leading-6 text-text-secondary">
              {task.status === "SUCCESS"
                ? "Результаты готовы для скачивания."
                : "Статус обновляется автоматически, пока задача не перейдёт в terminal state."}
            </p>
          </div>
          <StatusBadge status={task.status} />
        </div>
      </Card>

      <div className="grid gap-6 xl:grid-cols-[0.9fr_1.1fr]">
        <div className="space-y-6">
          <SectionPanel title="Сводка">
            <SummaryList
              items={[
                {
                  label: "Тип",
                  value: formatTaskTypeLabel(task.type),
                },
                {
                  label: "Создана",
                  value: formatDateTime(task.created_at),
                },
                {
                  label: "Обновлена",
                  value: formatDateTime(task.updated_at),
                },
                {
                  label: "Параметры",
                  value: renderParams(task.params),
                },
              ]}
            />
          </SectionPanel>

          <SectionPanel
            description="Секция синхронизируется с backend и остаётся корректной после refresh или прямого открытия карточки."
            title="Файлы"
          >
            {filesQuery.isPending && optimisticFiles.length === 0 ? (
              <LoadingState description="Загружаем список файлов, привязанных к задаче." />
            ) : filesQuery.isError ? (
              <ErrorState
                description="Не удалось получить список файлов, привязанных к задаче."
                title="Секция файлов недоступна"
              />
            ) : visibleFiles.length === 0 ? (
              <p className="text-sm leading-6 text-text-secondary">
                Для этой задачи пока нет загруженных файлов.
              </p>
            ) : (
              <div className="space-y-3">
                {visibleFiles.map((file) => (
                  <Card className="p-4" key={file.id}>
                    <div className="flex items-center justify-between gap-3">
                      <div>
                        <div className="text-sm font-medium text-text-primary">
                          {file.filename}
                        </div>
                        <div className="text-sm text-text-secondary">
                          {file.typeof}
                        </div>
                      </div>
                      <div className="text-sm text-success">
                        {filesQuery.isPending ? "Синхронизация..." : "Загружен"}
                      </div>
                    </div>
                  </Card>
                ))}
              </div>
            )}
          </SectionPanel>
        </div>

        <div className="space-y-6">
          {task.error || task.msg ? (
            <SectionPanel title="Сообщения и ошибки">
              <div className="space-y-3 text-sm leading-6 text-text-secondary">
                {task.error ? <p>Ошибка: {task.error}</p> : null}
                {task.msg ? <p>Сообщение: {task.msg}</p> : null}
              </div>
            </SectionPanel>
          ) : null}

          <SectionPanel title="Результаты">
            {task.status !== "SUCCESS" ? (
              <p className="text-sm leading-6 text-text-secondary">
                Результаты станут доступны после завершения обработки.
              </p>
            ) : resultsQuery.isPending ? (
              <p className="text-sm leading-6 text-text-secondary">
                Загружаем список готовых файлов.
              </p>
            ) : resultsQuery.isError ? (
              isAPIError(resultsQuery.error) &&
              resultsQuery.error.detail === "result_not_ready" ? (
                <p className="text-sm leading-6 text-warning">
                  Результат ещё не готов, хотя задача уже в статусе SUCCESS.
                </p>
              ) : isAPIError(resultsQuery.error) &&
                resultsQuery.error.detail === "result_unavailable" ? (
                <p className="text-sm leading-6 text-error">
                  Результат больше недоступен для скачивания.
                </p>
              ) : (
                <p className="text-sm leading-6 text-error">
                  Не удалось получить список результатов.
                </p>
              )
            ) : resultsQuery.data.items.length === 0 ? (
              <p className="text-sm leading-6 text-text-secondary">
                Список результатов пока пуст.
              </p>
            ) : (
              <div className="space-y-3">
                {resultsQuery.data.items.map((item) => (
                  <Card className="p-4" key={item.id}>
                    <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
                      <div>
                        <div className="text-sm font-medium text-text-primary">
                          {item.filename}
                        </div>
                        <div className="break-all text-sm text-text-secondary">
                          {item.id}
                        </div>
                      </div>
                      <a href={item.download_url}>
                        <Button size="sm">Скачать</Button>
                      </a>
                    </div>
                  </Card>
                ))}
              </div>
            )}
          </SectionPanel>
        </div>
      </div>
    </div>
  );
}
