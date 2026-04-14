import type {
  FileType,
  TaskDetail,
  TaskFileAnalysisResponse,
  TaskCreateRequest,
  TaskCreateResponse,
  TaskFileListResponse,
  TaskFileUploadResponse,
  TaskListResponse,
  TaskReadyResponse,
  TaskResultsResponse,
} from "@/shared/api/contracts";
import { request } from "@/shared/api/http";

export function getTaskList(limit: number) {
  return request<TaskListResponse>(`/api/task/list?limit=${limit}`);
}

export function getTask(taskId: string) {
  return request<TaskDetail>(`/api/task/${taskId}`);
}

export function getTaskFiles(taskId: string) {
  return request<TaskFileListResponse>(`/api/task/${taskId}/files`);
}

export function startTaskFileAnalysis(taskId: string, fileId: string) {
  return request<TaskFileAnalysisResponse>(
    `/api/task/${taskId}/files/${fileId}/analysis`,
    {
      body: JSON.stringify({ analysis_type: "MEDIA_INFO" }),
      headers: {
        "Content-Type": "application/json",
      },
      method: "POST",
    },
  );
}

export function getTaskFileAnalysis(taskId: string, fileId: string) {
  return request<TaskFileAnalysisResponse>(
    `/api/task/${taskId}/files/${fileId}/analysis`,
  );
}

export function createTask(payload: TaskCreateRequest) {
  return request<TaskCreateResponse>("/api/task/", {
    body: JSON.stringify(payload),
    headers: {
      "Content-Type": "application/json",
    },
    method: "POST",
  });
}

export async function uploadTaskFile(
  taskId: string,
  fileType: FileType,
  file: File,
) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await request<TaskFileUploadResponse>(
    `/api/task/${taskId}/upload?typeof=${fileType}`,
    {
      body: formData,
      method: "POST",
    },
  );

  return {
    ...response,
    filename: file.name,
    status: "uploaded" as const,
    typeof: fileType,
  };
}

export function markTaskReady(taskId: string) {
  return request<TaskReadyResponse>(`/api/task/${taskId}/ready`, {
    method: "POST",
  });
}

export function updateTaskParams(taskId: string, params: TaskDetail["params"]) {
  return request<TaskDetail>(`/api/task/${taskId}/params`, {
    body: JSON.stringify({ params }),
    headers: {
      "Content-Type": "application/json",
    },
    method: "PATCH",
  });
}

export function getTaskResults(taskId: string) {
  return request<TaskResultsResponse>(`/api/task/${taskId}/results`);
}
