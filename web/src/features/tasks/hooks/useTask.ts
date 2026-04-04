import { useQuery } from "@tanstack/react-query";

import { getTask } from "@/features/tasks/api/tasks";
import type { TaskStatus } from "@/shared/api/contracts";
import { TASK_POLLING_INTERVAL_MS } from "@/shared/config/constants";

const activeStatuses: TaskStatus[] = [
  "CREATED",
  "READY_TO_QUEUE",
  "IN_QUEUE",
  "PROCESSING",
];

export function shouldPollTaskStatus(status?: TaskStatus) {
  return Boolean(status && activeStatuses.includes(status));
}

export function useTask(taskId: string) {
  return useQuery({
    enabled: Boolean(taskId),
    queryFn: () => getTask(taskId),
    queryKey: ["tasks", "detail", taskId],
    refetchInterval(query) {
      const status = query.state.data?.status;
      return shouldPollTaskStatus(status) ? TASK_POLLING_INTERVAL_MS : false;
    },
  });
}
