import { useQuery } from "@tanstack/react-query";

import { getTaskFileAnalysis } from "@/features/tasks/api/tasks";
import type { FileAnalysisStatus } from "@/shared/api/contracts";
import { TASK_POLLING_INTERVAL_MS } from "@/shared/config/constants";

const activeStatuses: FileAnalysisStatus[] = [
  "READY_TO_QUEUE",
  "IN_QUEUE",
  "PROCESSING",
];

export function shouldPollTaskFileAnalysis(status?: FileAnalysisStatus) {
  return Boolean(status && activeStatuses.includes(status));
}

export function useTaskFileAnalysis(taskId: string, fileId: string | null) {
  return useQuery({
    enabled: Boolean(taskId && fileId),
    queryFn: () => getTaskFileAnalysis(taskId, fileId ?? ""),
    queryKey: ["tasks", "file-analysis", taskId, fileId],
    refetchInterval(query) {
      const status = query.state.data?.status;
      return shouldPollTaskFileAnalysis(status)
        ? TASK_POLLING_INTERVAL_MS
        : false;
    },
  });
}
