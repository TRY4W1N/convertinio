import { format } from "date-fns";
import { ru } from "date-fns/locale";

export function formatDateTime(value: string) {
  return format(new Date(value), "dd.MM.yyyy HH:mm", { locale: ru });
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
      return "Отклонена";
    default:
      return value;
  }
}
