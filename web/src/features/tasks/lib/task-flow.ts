import type {
  FileType,
  TaskParams,
  TaskType,
  UploadedTaskFile,
} from "@/shared/api/contracts";
import { formatDurationLabel, formatTaskTypeLabel } from "@/shared/lib/format";
import { taskConfigs } from "@/features/tasks/config/task-config";

export function buildTaskCreatePayload(
  taskType: TaskType,
  values: {
    font_size?: number;
    level?: string;
    to_format?: string;
  },
): TaskParams {
  switch (taskType) {
    case "SUBTITLING":
      return typeof values.font_size === "number"
        ? { font_size: values.font_size }
        : {};
    case "COMPRESSION":
      return typeof values.level === "string" ? { level: values.level } : {};
    case "CONVERTATION":
      return typeof values.to_format === "string"
        ? { to_format: values.to_format }
        : {};
    case "VIDEO_JOINING":
      return {};
    default:
      return {};
  }
}

export function checkFileRules(taskType: TaskType, files: UploadedTaskFile[]) {
  const rules = taskConfigs[taskType].fileRules;

  return rules.every((rule) => {
    const count = files.filter(
      (file) => file.typeof === rule.type && file.status === "uploaded",
    ).length;

    if (rule.max !== undefined && count > rule.max) {
      return false;
    }

    return count >= rule.min;
  });
}

export function describeFileRules(taskType: TaskType) {
  return taskConfigs[taskType].fileRules.map((rule) => rule.label).join(", ");
}

export function groupUploadedFiles(files: UploadedTaskFile[]) {
  return files.reduce<Record<FileType, UploadedTaskFile[]>>(
    (accumulator, file) => {
      accumulator[file.typeof].push(file);
      return accumulator;
    },
    { SUBTITLE: [], VIDEO: [] },
  );
}

export function buildTaskSummary(params: TaskParams, taskType: TaskType) {
  const items = [
    {
      label: "Тип задачи",
      value: formatTaskTypeLabel(taskType),
    },
  ];

  if (taskType === "SUBTITLING" && typeof params.font_size === "number") {
    items.push({
      label: "Размер шрифта",
      value: `${params.font_size}px`,
    });
  }

  if (taskType === "COMPRESSION" && typeof params.level === "string") {
    items.push({
      label: "Профиль сжатия",
      value: params.level,
    });
  }

  if (taskType === "CONVERTATION" && typeof params.to_format === "string") {
    items.push({
      label: "Формат результата",
      value: params.to_format.toUpperCase(),
    });
  }

  if (taskType === "VIDEO_JOINING") {
    items.push({
      label: "Параметры",
      value: "Дополнительные параметры не требуются",
    });
  }

  if (
    taskType === "VIDEO_CUTTING" &&
    typeof params.start_seconds === "number" &&
    typeof params.end_seconds === "number"
  ) {
    const contextSeconds = Math.max(params.start_seconds, params.end_seconds);
    items.push({
      label: "Диапазон",
      value: `${formatDurationLabel(
        params.start_seconds,
        contextSeconds,
      )} - ${formatDurationLabel(params.end_seconds, contextSeconds)}`,
    });
  }

  return items;
}
