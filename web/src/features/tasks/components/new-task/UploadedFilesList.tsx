import type { UploadedTaskFile } from "@/shared/api/contracts";
import { Card } from "@/shared/ui/Card";

type UploadedFilesListProps = {
  files: UploadedTaskFile[];
};

export function UploadedFilesList({ files }: UploadedFilesListProps) {
  if (files.length === 0) {
    return (
      <Card className="p-4 text-sm text-text-secondary">
        Загруженные файлы появятся здесь.
      </Card>
    );
  }

  return (
    <>
      {files.map((file) => (
        <Card className="p-4" key={file.id}>
          <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
            <div>
              <div className="text-sm font-medium text-text-primary">
                {file.filename}
              </div>
              <div className="text-sm text-text-secondary">{file.typeof}</div>
            </div>
            <div className="text-sm">
              {file.status === "uploading" ? (
                <span className="text-warning">Загрузка...</span>
              ) : null}
              {file.status === "uploaded" ? (
                <span className="text-success">Загружен</span>
              ) : null}
              {file.status === "failed" ? (
                <span className="text-error">
                  {file.error ?? "Ошибка загрузки"}
                </span>
              ) : null}
            </div>
          </div>
        </Card>
      ))}
    </>
  );
}
