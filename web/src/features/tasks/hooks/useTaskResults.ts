import { useQuery } from "@tanstack/react-query";

import { getTaskResults } from "@/features/tasks/api/tasks";

export function useTaskResults(taskId: string, enabled: boolean) {
  return useQuery({
    enabled: enabled && Boolean(taskId),
    queryFn: () => getTaskResults(taskId),
    queryKey: ["tasks", "results", taskId],
    retry: false,
  });
}
