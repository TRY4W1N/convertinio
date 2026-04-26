import { formatDurationLabel } from "@/shared/lib/format";

export const cuttingInputStepSeconds = 1;
export const minimumCuttingDurationSeconds = 0.1;

export type CuttingRange = {
  end: number;
  start: number;
};

export type CuttingRangeField = keyof CuttingRange;

export function roundToMilliseconds(value: number) {
  return Math.round(value * 1000) / 1000;
}

export function clamp(value: number, min: number, max: number) {
  return Math.min(Math.max(value, min), max);
}

export function formatAnalysisDurationLabel(value: number) {
  return formatDurationLabel(Math.round(value));
}

export function formatCuttingDurationLabel(
  value: number,
  contextSeconds: number,
) {
  return formatDurationLabel(value, contextSeconds);
}

export function validateCuttingRange(
  range: CuttingRange | null,
  durationSeconds: number | null,
) {
  if (range === null || durationSeconds === null) {
    return "Диапазон пока недоступен.";
  }
  if (range.start < 0) {
    return "Начало диапазона не может быть отрицательным.";
  }
  if (range.end <= range.start) {
    return "Конец диапазона должен быть больше начала.";
  }
  if (range.end > durationSeconds) {
    return "Диапазон выходит за пределы длительности видео.";
  }
  return null;
}

export function buildCuttingRange(
  current: CuttingRange,
  field: CuttingRangeField,
  value: number,
  maxSeconds = current.end,
) {
  const normalizedValue = roundToMilliseconds(value);

  if (field === "start") {
    const maxStart = Math.max(0, current.end - minimumCuttingDurationSeconds);
    return {
      ...current,
      start: clamp(normalizedValue, 0, maxStart),
    };
  }

  const minEnd = current.start + minimumCuttingDurationSeconds;
  return {
    ...current,
    end: clamp(normalizedValue, minEnd, maxSeconds),
  };
}
