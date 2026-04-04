import { useQuery } from "@tanstack/react-query";

import { getTaskList } from "@/features/tasks/api/tasks";

export function useTaskList(limit: number) {
  return useQuery({
    queryFn: () => getTaskList(limit),
    queryKey: ["tasks", "list", limit],
  });
}
