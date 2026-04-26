import { useQuery } from "@tanstack/react-query";

import { getTaskList } from "@/features/tasks/api/tasks";
import type { TaskListItem, TaskStatus } from "@/shared/api/contracts";
import { TASK_POLLING_INTERVAL_MS } from "@/shared/config/constants";

const taskListPollingStatuses: TaskStatus[] = [
  "READY_TO_QUEUE",
  "IN_QUEUE",
  "PROCESSING",
];

export function shouldPollTaskList(items?: TaskListItem[]) {
  return Boolean(
    items?.some((task) => taskListPollingStatuses.includes(task.status)),
  );
}

export function useTaskList(limit: number) {
  return useQuery({
    queryFn: () => getTaskList(limit),
    queryKey: ["tasks", "list", limit],
    refetchInterval(query) {
      return shouldPollTaskList(query.state.data?.items)
        ? TASK_POLLING_INTERVAL_MS
        : false;
    },
  });
}
