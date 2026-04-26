import type { UseQueryResult } from "@tanstack/react-query";

import { formatAnalysisDurationLabel } from "@/features/tasks/lib/video-cutting";
import type {
  FileType,
  TaskFileAnalysisResponse,
  TaskType,
  UploadedTaskFile,
} from "@/shared/api/contracts";
import { Card } from "@/shared/ui/Card";
import {
  FileDropzone,
  type FileDropzoneStatus,
} from "@/shared/ui/FileDropzone";
import { SectionPanel } from "@/shared/ui/SectionPanel";

import { UploadedFilesList } from "./UploadedFilesList";

type FilesStepProps = {
  analysisDurationSeconds: number | null;
  analysisQuery: UseQueryResult<TaskFileAnalysisResponse, Error>;
  cuttingFileLocked: boolean;
  getUploadSlotStatus: (fileType: FileType) => FileDropzoneStatus;
  isCuttingTask: boolean;
  isUploadSlotLocked: (fileType: FileType) => boolean;
  onFiles: (fileType: FileType, files: File[]) => void;
  selectedTaskType: TaskType;
  startAnalysisPending: boolean;
  subtitleFileExtension: string;
  uploadedFiles: UploadedTaskFile[];
  uploadSlotErrors: Partial<Record<FileType, string>>;
};

export function FilesStep({
  analysisDurationSeconds,
  analysisQuery,
  cuttingFileLocked,
  getUploadSlotStatus,
  isCuttingTask,
  isUploadSlotLocked,
  onFiles,
  selectedTaskType,
  startAnalysisPending,
  subtitleFileExtension,
  uploadedFiles,
  uploadSlotErrors,
}: FilesStepProps) {
  return (
    <SectionPanel
      description={
        isCuttingTask
          ? "Загрузите одно видео и дождитесь завершения анализа файла."
          : "Загрузить по одному файлу к задаче."
      }
      title={isCuttingTask ? "Шаг 2. Файл и анализ" : "Шаг 3. Файлы"}
    >
      <div className="space-y-4">
        {selectedTaskType === "SUBTITLING" ? (
          <div className="grid gap-4 md:grid-cols-2">
            <FileDropzone
              description="Ровно один входной видеофайл."
              disabled={isUploadSlotLocked("VIDEO")}
              label="Видео"
              onFiles={(files) => onFiles("VIDEO", files)}
              status={getUploadSlotStatus("VIDEO")}
              statusMessage={uploadSlotErrors.VIDEO}
            />
            <FileDropzone
              accept={subtitleFileExtension}
              description="Отдельный обязательный файл субтитров."
              disabled={isUploadSlotLocked("SUBTITLE")}
              label="Субтитры"
              onFiles={(files) => onFiles("SUBTITLE", files)}
              status={getUploadSlotStatus("SUBTITLE")}
              statusMessage={uploadSlotErrors.SUBTITLE}
            />
          </div>
        ) : null}

        {selectedTaskType === "COMPRESSION" ||
        selectedTaskType === "CONVERTATION" ? (
          <FileDropzone
            description="Ровно один входной видеофайл."
            disabled={isUploadSlotLocked("VIDEO")}
            label="Видео"
            onFiles={(files) => onFiles("VIDEO", files)}
            status={getUploadSlotStatus("VIDEO")}
            statusMessage={uploadSlotErrors.VIDEO}
          />
        ) : null}

        {selectedTaskType === "VIDEO_JOINING" ? (
          <FileDropzone
            description="Выберите минимум два видеофайла. Порядок выбора влияет на итоговый результат."
            label="Видео для склейки"
            multiple
            onFiles={(files) => onFiles("VIDEO", files)}
          />
        ) : null}

        {selectedTaskType === "VIDEO_CUTTING" ? (
          <div className="space-y-4">
            <FileDropzone
              description="Ровно один входной видеофайл. После загрузки анализ запускается автоматически."
              disabled={cuttingFileLocked || isUploadSlotLocked("VIDEO")}
              label="Видео"
              onFiles={(files) => onFiles("VIDEO", files)}
              status={getUploadSlotStatus("VIDEO")}
              statusMessage={uploadSlotErrors.VIDEO}
            />
            {uploadedFiles.some((file) => file.status === "uploaded") ? (
              <Card className="p-4">
                <div className="space-y-2 text-sm">
                  <div className="font-medium text-text-primary">
                    Анализ файла
                  </div>
                  {startAnalysisPending ? (
                    <div className="text-warning">
                      Запускаем анализ видео...
                    </div>
                  ) : null}
                  {analysisQuery.isPending ? (
                    <div className="text-warning">
                      Ожидаем результаты анализа...
                    </div>
                  ) : null}
                  {analysisQuery.data?.status === "READY_TO_QUEUE" ||
                  analysisQuery.data?.status === "IN_QUEUE" ||
                  analysisQuery.data?.status === "PROCESSING" ? (
                    <div className="text-warning">
                      Видео анализируется, это может занять несколько секунд.
                    </div>
                  ) : null}
                  {analysisQuery.data?.status === "SUCCESS" ? (
                    <div className="text-success">
                      Анализ завершён. Длительность видео:{" "}
                      {formatAnalysisDurationLabel(
                        analysisDurationSeconds ?? 0,
                      )}
                    </div>
                  ) : null}
                  {analysisQuery.data?.status === "ERROR" ? (
                    <div className="text-error">
                      {analysisQuery.data.msg ??
                        "Анализ видео завершился с ошибкой."}
                    </div>
                  ) : null}
                </div>
              </Card>
            ) : null}
          </div>
        ) : null}

        <div className="space-y-3">
          <UploadedFilesList files={uploadedFiles} />
        </div>
      </div>
    </SectionPanel>
  );
}
