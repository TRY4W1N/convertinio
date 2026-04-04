import { useQuery } from "@tanstack/react-query";

import { getTaskFiles } from "@/features/tasks/api/tasks";

export function useTaskFiles(taskId: string) {
  return useQuery({
    enabled: Boolean(taskId),
    queryFn: () => getTaskFiles(taskId),
    queryKey: ["tasks", "files", taskId],
  });
}
