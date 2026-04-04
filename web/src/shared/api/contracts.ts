import type { components } from "@/shared/api/generated/schema";

export type Theme = "light" | "dark";

export type TaskType = components["schemas"]["TaskType"];
export type TaskStatus = components["schemas"]["TaskStatus"];
export type FileType = components["schemas"]["FileType"];
export type CompressLevel =
  | "LIGHT"
  | "MODERATE"
  | "MEDIUM"
  | "STRONG"
  | "ULTRA"
  | "SHAKAL";
export type VideoFormat =
  | "mp4"
  | "mkv"
  | "avi"
  | "mov"
  | "flv"
  | "webm"
  | "wmv"
  | "mpeg"
  | "gif";

export type TaskParams =
  components["schemas"]["TaskCreateRequestSchema"]["params"];

export type UserSession = components["schemas"]["UserWebLoginResponseSchema"];
export type LoginRequest = components["schemas"]["UserWebLoginRequestSchema"];
export type RegisterRequest =
  components["schemas"]["UserRegisterWebRequestSchema"];
export type RegisterResponse =
  components["schemas"]["UserRegisterResponseSchema"];

export type TaskListItem = components["schemas"]["TaskListItemResponseSchema"];
export type TaskListResponse = components["schemas"]["TaskListResponseSchema"];
export type TaskDetail = components["schemas"]["TaskGetResponseSchema"];
export type TaskCreateRequest =
  components["schemas"]["TaskCreateRequestSchema"];
export type TaskCreateResponse =
  components["schemas"]["TaskCreateResponseSchema"];
export type TaskFileUploadResponse =
  components["schemas"]["TaskFileUploadResponseSchema"];
export type TaskFileItem = components["schemas"]["TaskFileItemSchema"];
export type TaskFileListResponse =
  components["schemas"]["TaskFileListResponseSchema"];
export type TaskResultItem = components["schemas"]["TaskResultItemSchema"];
export type TaskResultsResponse =
  components["schemas"]["TaskResultListResponseSchema"];
export type TaskReadyResponse =
  components["schemas"]["TaskMarkReadyResponseSchema"];

export type UploadedTaskFile = TaskFileItem & {
  error?: string;
  status: "uploading" | "uploaded" | "failed";
};
