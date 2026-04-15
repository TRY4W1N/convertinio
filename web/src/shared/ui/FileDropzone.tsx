import { useState, type ChangeEvent, type DragEvent } from "react";

import { cn } from "@/shared/lib/cn";

export type FileDropzoneStatus = "idle" | "loading" | "success" | "error";

type FileDropzoneProps = {
  accept?: string;
  description: string;
  disabled?: boolean;
  label: string;
  multiple?: boolean;
  onFiles: (files: File[]) => void;
  status?: FileDropzoneStatus;
  statusMessage?: string;
};

export function FileDropzone({
  accept,
  description,
  disabled = false,
  label,
  multiple = false,
  onFiles,
  status = "idle",
  statusMessage,
}: FileDropzoneProps) {
  const [isDragging, setIsDragging] = useState(false);
  const statusLabel =
    status === "success"
      ? "✓ Готово"
      : status === "loading"
        ? "Загрузка..."
        : status === "error"
          ? "Ошибка"
          : null;
  const actionLabel =
    status === "success"
      ? "Файл выбран"
      : status === "error"
        ? "Заменить файл"
        : `Выбрать ${multiple ? "файлы" : "файл"}`;
  const visibleMessage = statusMessage ?? description;

  function pickFiles(files: File[]) {
    if (disabled || files.length === 0) {
      return;
    }
    onFiles(multiple ? files : files.slice(0, 1));
  }

  function handleInputChange(event: ChangeEvent<HTMLInputElement>) {
    pickFiles(Array.from(event.target.files ?? []));
    event.target.value = "";
  }

  function handleDragOver(event: DragEvent<HTMLLabelElement>) {
    if (disabled) {
      return;
    }
    event.preventDefault();
    event.dataTransfer.dropEffect = "copy";
    setIsDragging(true);
  }

  function handleDragLeave(event: DragEvent<HTMLLabelElement>) {
    if (!event.currentTarget.contains(event.relatedTarget as Node | null)) {
      setIsDragging(false);
    }
  }

  function handleDrop(event: DragEvent<HTMLLabelElement>) {
    if (disabled) {
      return;
    }
    event.preventDefault();
    setIsDragging(false);
    pickFiles(Array.from(event.dataTransfer.files));
  }

  return (
    <label
      className={cn(
        "flex cursor-pointer flex-col gap-3 rounded-3xl border border-dashed border-border bg-surface-elevated p-5 transition hover:border-accent/40 hover:bg-surface",
        isDragging && "border-accent bg-accent/10",
        status === "success" &&
          "border-success/60 bg-success/10 hover:border-success/70 hover:bg-success/10",
        status === "loading" &&
          "border-warning/60 bg-warning/10 hover:border-warning/70 hover:bg-warning/10",
        status === "error" &&
          "border-error/60 bg-error/10 hover:border-error/70 hover:bg-error/10",
        disabled && status === "idle" && "cursor-not-allowed opacity-60",
        disabled && status !== "idle" && "cursor-not-allowed",
      )}
      onDragLeave={handleDragLeave}
      onDragOver={handleDragOver}
      onDrop={handleDrop}
    >
      <span className="flex items-start justify-between gap-3">
        <span className="text-sm font-medium text-text-primary">{label}</span>
        {statusLabel ? (
          <span
            className={cn(
              "shrink-0 rounded-full px-3 py-1 text-xs font-semibold",
              status === "success"
                ? "bg-success/15 text-success"
                : status === "error"
                  ? "bg-error/15 text-error"
                  : "bg-warning/15 text-warning",
            )}
          >
            {statusLabel}
          </span>
        ) : null}
      </span>
      <span
        className={cn(
          "text-sm leading-6",
          status === "error" ? "text-error" : "text-text-secondary",
        )}
      >
        {visibleMessage}
      </span>
      <input
        accept={accept}
        className="sr-only"
        disabled={disabled}
        multiple={multiple}
        onChange={handleInputChange}
        type="file"
      />
      <span
        className={cn(
          "text-sm font-medium",
          disabled ? "text-text-muted" : "text-accent",
        )}
      >
        {actionLabel}
      </span>
    </label>
  );
}
