import type { ChangeEventHandler } from "react";

import { cn } from "@/shared/lib/cn";

type FileDropzoneProps = {
  accept?: string;
  description: string;
  disabled?: boolean;
  label: string;
  multiple?: boolean;
  onChange: ChangeEventHandler<HTMLInputElement>;
};

export function FileDropzone({
  accept,
  description,
  disabled = false,
  label,
  multiple = false,
  onChange,
}: FileDropzoneProps) {
  return (
    <label
      className={cn(
        "flex cursor-pointer flex-col gap-3 rounded-3xl border border-dashed border-border bg-surface-elevated p-5 transition hover:border-accent/40 hover:bg-surface",
        disabled && "cursor-not-allowed opacity-60",
      )}
    >
      <span className="text-sm font-medium text-text-primary">{label}</span>
      <span className="text-sm leading-6 text-text-secondary">
        {description}
      </span>
      <input
        accept={accept}
        className="sr-only"
        disabled={disabled}
        multiple={multiple}
        onChange={onChange}
        type="file"
      />
      <span className="text-sm font-medium text-accent">
        Выбрать {multiple ? "файлы" : "файл"}
      </span>
    </label>
  );
}
