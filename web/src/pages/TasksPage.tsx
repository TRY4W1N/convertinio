import { Link, Navigate } from "react-router-dom";

import { useTaskList } from "@/features/tasks/hooks/useTaskList";
import { DEFAULT_TASK_LIST_LIMIT } from "@/shared/config/constants";
import { isAPIError } from "@/shared/lib/errors";
import { Button } from "@/shared/ui/Button";
import { EmptyState } from "@/shared/ui/EmptyState";
import { ErrorState } from "@/shared/ui/ErrorState";
import { LoadingState } from "@/shared/ui/LoadingState";
import { PageHeader } from "@/shared/ui/PageHeader";
import { TaskRow } from "@/shared/ui/TaskRow";

export function TasksPage() {
  const query = useTaskList(DEFAULT_TASK_LIST_LIMIT);

  if (query.isPending) {
    return (
      <LoadingState description="Загружаем список задач и последние статусы." />
    );
  }

  if (query.isError) {
    if (isAPIError(query.error) && query.error.status === 401) {
      return <Navigate replace to="/login" />;
    }

    return (
      <ErrorState
        description="Не удалось получить список задач пользователя."
        title="Список задач недоступен"
        action={
          <Button
            onClick={() => {
              void query.refetch();
            }}
            variant="secondary"
          >
            Повторить
          </Button>
        }
      />
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        action={
          <Link to="/new">
            <Button>Создать задачу</Button>
          </Link>
        }
        description="Следите за очередью задач, статусами обработки и переходите в карточку результата."
        eyebrow="Рабочая область"
        title="Мои задачи"
      />

      {query.data.items.length === 0 ? (
        <EmptyState
          action={
            <Link to="/new">
              <Button>Перейти к созданию</Button>
            </Link>
          }
          description="Новая задача сразу появится здесь после выбора типа и параметров."
          title="Пока нет ни одной задачи"
        />
      ) : (
        <div className="space-y-4">
          {query.data.items.map((task) => (
            <TaskRow key={task.id} task={task} />
          ))}
        </div>
      )}
    </div>
  );
}
