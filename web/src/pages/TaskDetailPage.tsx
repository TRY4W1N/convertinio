import { useLocation, useParams, Navigate } from "react-router-dom";

import { useTaskFiles } from "@/features/tasks/hooks/useTaskFiles";
import { useTask } from "@/features/tasks/hooks/useTask";
import { useTaskResults } from "@/features/tasks/hooks/useTaskResults";
import type {
  TaskFileItem,
  TaskStatus,
  UploadedTaskFile,
} from "@/shared/api/contracts";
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

function getTaskStatusDescription(status: TaskStatus) {
  switch (status) {
    case "SUCCESS":
      return "Результаты готовы для скачивания.";
    case "ERROR":
      return "Во время обработки возникла ошибка.";
    case "REJECT":
      return "Задача была отклонена.";
    default:
      return "Статус обновляется автоматически до завершения обработки.";
  }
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
    return <LoadingState description="Загружаем данные задачи." />;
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
  const technicalItems = [
    {
      label: "ID задачи",
      value: task.id,
    },
    {
      label: "ID файлов",
      value:
        visibleFiles.length > 0
          ? visibleFiles.map((file) => file.id).join(", ")
          : "Файлы ещё не загружены",
    },
    {
      label: "ID результатов",
      value: resultsQuery.data?.items.length
        ? resultsQuery.data.items.map((item) => item.id).join(", ")
        : "Результаты ещё не готовы",
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        description="Здесь собраны статус задачи, загруженные файлы и готовые результаты."
        eyebrow="Карточка задачи"
        title={formatTaskTypeLabel(task.type)}
      />

      <div className="grid gap-6 xl:grid-cols-[0.95fr_1.05fr]">
        <div className="space-y-6">
          <SectionPanel
            action={<StatusBadge status={task.status} />}
            title="О задаче"
          >
            <p className="mb-5 text-sm leading-6 text-text-secondary">
              {getTaskStatusDescription(task.status)}
            </p>
            <SummaryList
              items={[
                {
                  label: "Тип",
                  value: formatTaskTypeLabel(task.type),
                },
                {
                  label: "Параметры",
                  value: renderParams(task.params),
                },
                {
                  label: "Создана",
                  value: formatDateTime(task.created_at),
                },
                {
                  label: "Обновлена",
                  value: formatDateTime(task.updated_at),
                },
              ]}
            />
          </SectionPanel>
          {task.error || task.msg ? (
            <SectionPanel title="Сообщения и ошибки">
              <div className="space-y-3 text-sm leading-6 text-text-secondary">
                {task.error ? <p>Ошибка: {task.error}</p> : null}
                {task.msg ? <p>Сообщение: {task.msg}</p> : null}
              </div>
            </SectionPanel>
          ) : null}

          <Card className="p-6 md:p-7">
            <details className="group">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-3 text-lg font-semibold text-text-primary">
                <span>Техническая информация</span>
                <span
                  className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-surface-elevated text-text-secondary transition group-open:rotate-180"
                  title="Показать или скрыть техническую информацию"
                >
                  <svg
                    aria-hidden="true"
                    className="h-4 w-4"
                    fill="none"
                    stroke="currentColor"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth="1.8"
                    viewBox="0 0 24 24"
                  >
                    <path d="m6 9 6 6 6-6" />
                  </svg>
                </span>
              </summary>
              <p className="mt-2 text-sm leading-6 text-text-secondary">
                Здесь собраны служебные идентификаторы задачи, файлов и
                результатов.
              </p>
              <div className="mt-5">
                <SummaryList items={technicalItems} />
              </div>
            </details>
          </Card>
        </div>

        <div className="space-y-6">
          <SectionPanel
            description="Файлы, загруженные для этой задачи."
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
