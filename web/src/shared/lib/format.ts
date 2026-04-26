import { format } from "date-fns";
import { ru } from "date-fns/locale";

const secondsFractionDigits = 3;

function padTimePart(value: number) {
  return String(value).padStart(2, "0");
}

function trimFraction(value: number) {
  return value
    .toFixed(secondsFractionDigits)
    .replace(/0+$/, "")
    .replace(/\.$/, "");
}

function formatSecondsPart(value: number) {
  const [wholeSeconds, fraction] = trimFraction(value).split(".");
  return `${padTimePart(Number(wholeSeconds))}${fraction ? `.${fraction}` : ""}`;
}

export function formatDateTime(value: string) {
  return format(new Date(value), "dd.MM.yyyy HH:mm", { locale: ru });
}

export function formatDurationLabel(value: number, contextSeconds = value) {
  const safeValue = Math.max(0, value);
  const hours = Math.floor(safeValue / 3600);
  const minutes = Math.floor((safeValue % 3600) / 60);
  const seconds = safeValue - hours * 3600 - minutes * 60;
  const secondsLabel = formatSecondsPart(seconds);

  if (contextSeconds >= 3600) {
    return `${padTimePart(hours)}:${padTimePart(minutes)}:${secondsLabel}`;
  }

  if (contextSeconds >= 60) {
    return `${padTimePart(minutes)}:${secondsLabel}`;
  }

  return `${trimFraction(safeValue)} с`;
}

export function parseDurationInput(value: string) {
  const normalizedValue = value.trim().replace(",", ".");
  if (!normalizedValue) {
    return null;
  }

  const parts = normalizedValue.split(":");
  if (parts.length > 3 || parts.some((part) => part.trim() === "")) {
    return null;
  }

  if (parts.length === 1) {
    const seconds = Number(parts[0]);
    return Number.isFinite(seconds) && seconds >= 0 ? seconds : null;
  }

  if (!parts.every((part) => /^\d+(\.\d+)?$/.test(part))) {
    return null;
  }

  const numericParts = parts.map(Number);
  if (numericParts.some((part) => !Number.isFinite(part) || part < 0)) {
    return null;
  }

  if (parts.slice(0, -1).some((part) => part.includes("."))) {
    return null;
  }

  if (numericParts.slice(1).some((part) => part >= 60)) {
    return null;
  }

  if (numericParts.length === 2) {
    const [minutes = 0, seconds = 0] = numericParts;
    return minutes * 60 + seconds;
  }

  const [hours = 0, minutes = 0, seconds = 0] = numericParts;
  return hours * 3600 + minutes * 60 + seconds;
}

export function formatTaskTypeLabel(value: string) {
  switch (value) {
    case "SUBTITLING":
      return "Субтитры";
    case "COMPRESSION":
      return "Сжатие";
    case "CONVERTATION":
      return "Конвертация";
    case "VIDEO_JOINING":
      return "Склейка видео";
    case "VIDEO_CUTTING":
      return "Нарезка видео";
    default:
      return value;
  }
}

export function formatTaskStatusLabel(value: string) {
  switch (value) {
    case "CREATED":
      return "Черновик";
    case "READY_TO_QUEUE":
      return "Готова к очереди";
    case "IN_QUEUE":
      return "В очереди";
    case "PROCESSING":
      return "Обрабатывается";
    case "SUCCESS":
      return "Готово";
    case "ERROR":
      return "Ошибка";
    case "REJECT":
      return "Отменена";
    default:
      return value;
  }
}
