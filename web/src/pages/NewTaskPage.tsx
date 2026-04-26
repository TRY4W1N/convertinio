import { useEffect, useMemo, useState } from "react";

import { useMutation } from "@tanstack/react-query";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { useNavigate } from "react-router-dom";

import {
  createTask,
  markTaskReady,
  startTaskFileAnalysis,
  updateTaskParams,
  uploadTaskFile,
} from "@/features/tasks/api/tasks";
import {
  activeTaskTypes,
  compressLevelOptions,
  taskConfigs,
  videoFormatOptions,
} from "@/features/tasks/config/task-config";
import { useTaskFileAnalysis } from "@/features/tasks/hooks/useTaskFileAnalysis";
import {
  buildTaskCreatePayload,
  buildTaskSummary,
  checkFileRules,
  describeFileRules,
} from "@/features/tasks/lib/task-flow";
import {
  taskWizardSchema,
  type TaskWizardFormValues,
} from "@/features/tasks/schemas/task-form";
import type {
  FileType,
  TaskParams,
  TaskType,
  UploadedTaskFile,
} from "@/shared/api/contracts";
import { isAPIError } from "@/shared/lib/errors";
import {
  formatDurationLabel,
  formatTaskTypeLabel,
  parseDurationInput,
} from "@/shared/lib/format";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { ErrorState } from "@/shared/ui/ErrorState";
import { FieldError } from "@/shared/ui/FieldError";
import {
  FileDropzone,
  type FileDropzoneStatus,
} from "@/shared/ui/FileDropzone";
import { Input } from "@/shared/ui/Input";
import { PageHeader } from "@/shared/ui/PageHeader";
import { SectionPanel } from "@/shared/ui/SectionPanel";
import { Stepper } from "@/shared/ui/Stepper";
import { SummaryList } from "@/shared/ui/SummaryList";

const defaultSteps = ["Тип задачи", "Параметры", "Файлы", "Проверка"];
const cuttingSteps = ["Тип задачи", "Файлы", "Диапазон", "Проверка"];
const cuttingInputStepSeconds = 1;
const minimumCuttingDurationSeconds = 0.1;
const subtitleFileExtension = ".srt";

type CuttingRange = {
  end: number;
  start: number;
};

type CuttingRangeField = keyof CuttingRange;

function roundToMilliseconds(value: number) {
  return Math.round(value * 1000) / 1000;
}

function clamp(value: number, min: number, max: number) {
  return Math.min(Math.max(value, min), max);
}

function formatAnalysisDurationLabel(value: number) {
  return formatDurationLabel(Math.round(value));
}

function validateCuttingRange(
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

function isSubtitleFileAllowed(file: File) {
  return file.name.toLowerCase().endsWith(subtitleFileExtension);
}

export function NewTaskPage() {
  const navigate = useNavigate();
  const [currentStep, setCurrentStep] = useState(0);
  const [draftTaskId, setDraftTaskId] = useState<string | null>(null);
  const [uploadedFiles, setUploadedFiles] = useState<UploadedTaskFile[]>([]);
  const [stepError, setStepError] = useState<string | null>(null);
  const [uploadSlotErrors, setUploadSlotErrors] = useState<
    Partial<Record<FileType, string>>
  >({});
  const [cuttingAnalysisFileId, setCuttingAnalysisFileId] = useState<
    string | null
  >(null);
  const [cuttingRange, setCuttingRange] = useState<CuttingRange | null>(null);
  const [cuttingInputErrors, setCuttingInputErrors] = useState<
    Partial<Record<CuttingRangeField, string>>
  >({});
  const [cuttingInputValues, setCuttingInputValues] = useState<
    Record<CuttingRangeField, string>
  >({
    end: "",
    start: "",
  });
  const [focusedCuttingField, setFocusedCuttingField] =
    useState<CuttingRangeField | null>(null);

  const form = useForm<TaskWizardFormValues>({
    defaultValues: {
      font_size: 20,
      level: "MODERATE",
      taskType: "SUBTITLING",
      to_format: "mp4",
    },
    resolver: zodResolver(taskWizardSchema),
  });

  const selectedTaskType = form.watch("taskType");
  const fontSize = form.watch("font_size");
  const compressionLevel = form.watch("level");
  const targetFormat = form.watch("to_format");
  const isCuttingTask = selectedTaskType === "VIDEO_CUTTING";
  const currentConfig = taskConfigs[selectedTaskType];
  const isLocked = draftTaskId !== null;
  const steps = isCuttingTask ? cuttingSteps : defaultSteps;
  const createPayload = useMemo(
    () =>
      buildTaskCreatePayload(selectedTaskType, {
        font_size: fontSize,
        level: compressionLevel,
        to_format: targetFormat,
      }),
    [compressionLevel, fontSize, selectedTaskType, targetFormat],
  );
  const reviewParams = useMemo<TaskParams>(() => {
    if (isCuttingTask && cuttingRange !== null) {
      return {
        end_seconds: cuttingRange.end,
        start_seconds: cuttingRange.start,
      };
    }
    return createPayload;
  }, [createPayload, cuttingRange, isCuttingTask]);

  const analysisQuery = useTaskFileAnalysis(
    draftTaskId ?? "",
    isCuttingTask ? cuttingAnalysisFileId : null,
  );
  const analysisDurationSeconds =
    analysisQuery.data?.result?.duration_seconds ?? null;
  const cuttingTimeContextSeconds =
    analysisDurationSeconds ?? Math.max(cuttingRange?.end ?? 0, 0);
  const cuttingFileLocked =
    isCuttingTask &&
    uploadedFiles.some(
      (file) => file.typeof === "VIDEO" && file.status !== "failed",
    );
  const getUploadSlotStatus = (fileType: FileType): FileDropzoneStatus => {
    const files = uploadedFiles.filter((file) => file.typeof === fileType);
    if (files.some((file) => file.status === "uploading")) {
      return "loading";
    }
    if (files.some((file) => file.status === "uploaded")) {
      return "success";
    }
    if (uploadSlotErrors[fileType]) {
      return "error";
    }
    return "idle";
  };
  const isUploadSlotLocked = (fileType: FileType) =>
    getUploadSlotStatus(fileType) === "success";

  useEffect(() => {
    if (
      !isCuttingTask ||
      analysisQuery.data?.status !== "SUCCESS" ||
      analysisDurationSeconds === null ||
      cuttingRange !== null
    ) {
      return;
    }
    setCuttingRange({
      end: roundToMilliseconds(analysisDurationSeconds),
      start: 0,
    });
  }, [
    analysisDurationSeconds,
    analysisQuery.data?.status,
    cuttingRange,
    isCuttingTask,
  ]);

  useEffect(() => {
    if (cuttingRange === null) {
      setCuttingInputValues({ end: "", start: "" });
      setCuttingInputErrors({});
      return;
    }

    setCuttingInputValues((current) => ({
      end:
        focusedCuttingField === "end" || cuttingInputErrors.end
          ? current.end
          : formatDurationLabel(cuttingRange.end, cuttingTimeContextSeconds),
      start:
        focusedCuttingField === "start" || cuttingInputErrors.start
          ? current.start
          : formatDurationLabel(cuttingRange.start, cuttingTimeContextSeconds),
    }));
  }, [
    cuttingInputErrors.end,
    cuttingInputErrors.start,
    cuttingRange,
    cuttingTimeContextSeconds,
    focusedCuttingField,
  ]);

  const createTaskMutation = useMutation({
    mutationFn: createTask,
    onSuccess: (response) => {
      setDraftTaskId(response.id);
    },
  });

  const startAnalysisMutation = useMutation({
    mutationFn: async (payload: { fileId: string; taskId: string }) =>
      startTaskFileAnalysis(payload.taskId, payload.fileId),
    onSuccess: (response) => {
      setCuttingAnalysisFileId(response.file_id);
    },
    onError: () => {
      setStepError("Не удалось запустить анализ загруженного видео.");
    },
  });

  const uploadMutation = useMutation({
    mutationFn: async (payload: {
      file: File;
      taskId: string;
      fileType: FileType;
      localId: string;
    }) => {
      const response = await uploadTaskFile(
        payload.taskId,
        payload.fileType,
        payload.file,
      );
      return {
        ...response,
        localId: payload.localId,
      };
    },
    onSuccess: (response) => {
      setUploadedFiles((current) =>
        current.map((file) =>
          file.id === response.localId
            ? {
                ...response,
                id: response.id,
              }
            : file,
        ),
      );
      if (isCuttingTask) {
        setCuttingRange(null);
        startAnalysisMutation.mutate({
          fileId: response.id,
          taskId: response.task_id,
        });
      }
    },
    onError: (error, variables) => {
      const message =
        isAPIError(error) && error.code === "invalid_operation"
          ? "Текущая задача не принимает этот файл на данном шаге."
          : "Не удалось загрузить файл.";
      setUploadSlotErrors((current) => ({
        ...current,
        [variables.fileType]: `${message} Замените файл.`,
      }));

      setUploadedFiles((current) =>
        current.map((file) =>
          file.id === variables.localId
            ? {
                ...file,
                error: message,
                status: "failed",
              }
            : file,
        ),
      );
    },
  });

  const updateParamsMutation = useMutation({
    mutationFn: async (payload: { params: TaskParams; taskId: string }) =>
      updateTaskParams(payload.taskId, payload.params),
  });

  const readyMutation = useMutation({
    mutationFn: markTaskReady,
    onSuccess: (_, taskId) => {
      void navigate(`/task/${taskId}`, {
        replace: true,
        state: {
          uploadedFiles: uploadedFiles.filter(
            (file) => file.status === "uploaded",
          ),
        },
      });
    },
  });

  const requiredFilesSatisfied = checkFileRules(
    selectedTaskType,
    uploadedFiles,
  );

  function resetDraftState() {
    setDraftTaskId(null);
    setUploadedFiles([]);
    setUploadSlotErrors({});
    setCuttingAnalysisFileId(null);
    setCuttingRange(null);
    setCuttingInputErrors({});
    setCuttingInputValues({ end: "", start: "" });
    setFocusedCuttingField(null);
    createTaskMutation.reset();
    uploadMutation.reset();
    updateParamsMutation.reset();
    readyMutation.reset();
  }

  function handleTaskTypeSelect(taskType: TaskType) {
    if (taskConfigs[taskType].disabled) {
      return;
    }

    if (taskType !== selectedTaskType && isLocked) {
      resetDraftState();
    }
    form.setValue("taskType", taskType, { shouldValidate: true });
    setStepError(null);
  }

  function formatCuttingTime(value: number) {
    return formatDurationLabel(value, cuttingTimeContextSeconds);
  }

  function buildCuttingRange(
    current: CuttingRange,
    field: CuttingRangeField,
    value: number,
  ) {
    const maxSeconds = analysisDurationSeconds ?? current.end;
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

  function updateCuttingRange(field: CuttingRangeField, value: number) {
    setCuttingRange((current) => {
      if (current === null) {
        return current;
      }
      return buildCuttingRange(current, field, value);
    });
  }

  function handleCuttingInputChange(
    field: CuttingRangeField,
    rawValue: string,
  ) {
    setCuttingInputValues((current) => ({
      ...current,
      [field]: rawValue,
    }));

    const parsedValue = parseDurationInput(rawValue);
    if (parsedValue === null) {
      setCuttingInputErrors((current) => ({
        ...current,
        [field]: "Введите время в формате ss, mm:ss или hh:mm:ss.",
      }));
      return;
    }

    setCuttingInputErrors((current) => ({
      ...current,
      [field]: undefined,
    }));
    updateCuttingRange(field, parsedValue);
  }

  function normalizeCuttingInput(field: CuttingRangeField) {
    setFocusedCuttingField(null);
    if (cuttingInputErrors[field]) {
      return;
    }

    setCuttingInputValues((current) => {
      if (cuttingRange === null) {
        return {
          ...current,
          [field]: "",
        };
      }
      return {
        ...current,
        [field]: formatCuttingTime(cuttingRange[field]),
      };
    });
  }

  async function handleNext() {
    setStepError(null);

    if (isCuttingTask) {
      if (currentStep === 0) {
        if (currentConfig.disabled) {
          setStepError("Этот тип задачи пока недоступен.");
          return;
        }
        if (!draftTaskId) {
          createTaskMutation.mutate(
            {
              params: {},
              type: selectedTaskType,
            },
            {
              onSuccess: () => {
                setCurrentStep(1);
              },
              onError: () => {
                setStepError("Не удалось создать задачу.");
              },
            },
          );
          return;
        }
        setCurrentStep(1);
        return;
      }

      if (currentStep === 1) {
        if (!requiredFilesSatisfied) {
          setStepError(
            `Не хватает обязательных файлов: ${describeFileRules(selectedTaskType)}`,
          );
          return;
        }
        if (startAnalysisMutation.isPending) {
          setStepError("Запускаем анализ загруженного видео.");
          return;
        }
        if (!analysisQuery.data) {
          setStepError("Анализ файла ещё не запущен.");
          return;
        }
        if (analysisQuery.data.status === "ERROR") {
          setStepError(
            analysisQuery.data.msg ?? "Анализ видео завершился с ошибкой.",
          );
          return;
        }
        if (analysisQuery.data.status !== "SUCCESS") {
          setStepError("Дождитесь завершения анализа видео.");
          return;
        }
        setCurrentStep(2);
        return;
      }

      if (currentStep === 2) {
        if (cuttingInputErrors.start || cuttingInputErrors.end) {
          setStepError("Исправьте время начала и конца диапазона.");
          return;
        }
        const validationError = validateCuttingRange(
          cuttingRange,
          analysisDurationSeconds,
        );
        if (validationError) {
          setStepError(validationError);
          return;
        }
        if (!draftTaskId || cuttingRange === null) {
          setStepError("Не удалось определить диапазон обрезки.");
          return;
        }
        updateParamsMutation.mutate(
          {
            params: {
              end_seconds: cuttingRange.end,
              start_seconds: cuttingRange.start,
            },
            taskId: draftTaskId,
          },
          {
            onSuccess: () => {
              setCurrentStep(3);
            },
            onError: (error) => {
              if (isAPIError(error) && error.code === "invalid_task_params") {
                setStepError("Диапазон обрезки не прошёл серверную валидацию.");
                return;
              }
              if (isAPIError(error) && error.code === "invalid_operation") {
                setStepError(
                  "Не удалось сохранить диапазон: задача или файл уже недоступны для изменения.",
                );
                return;
              }
              setStepError("Не удалось сохранить диапазон обрезки.");
            },
          },
        );
      }
      return;
    }

    if (currentStep === 0) {
      if (currentConfig.disabled) {
        setStepError("Этот тип задачи пока недоступен.");
        return;
      }
      setCurrentStep(1);
      return;
    }

    if (currentStep === 1) {
      const isValid = await form.trigger();
      if (!isValid) {
        return;
      }
      const currentCreatePayload = buildTaskCreatePayload(
        selectedTaskType,
        form.getValues(),
      );

      if (!draftTaskId) {
        createTaskMutation.mutate(
          {
            params: currentCreatePayload,
            type: selectedTaskType,
          },
          {
            onSuccess: () => {
              setCurrentStep(2);
            },
            onError: () => {
              setStepError("Не удалось создать задачу.");
            },
          },
        );
        return;
      }

      setCurrentStep(2);
      return;
    }

    if (currentStep === 2) {
      if (!requiredFilesSatisfied) {
        setStepError(
          `Не хватает обязательных файлов: ${describeFileRules(selectedTaskType)}`,
        );
        return;
      }
      setCurrentStep(3);
    }
  }

  function handleBack() {
    setStepError(null);
    setCurrentStep((current) => Math.max(0, current - 1));
  }

  function queueFiles(fileType: FileType, files: File[]) {
    if (!draftTaskId || files.length === 0) {
      return;
    }

    if (
      fileType === "SUBTITLE" &&
      files.some((file) => !isSubtitleFileAllowed(file))
    ) {
      setUploadSlotErrors((current) => ({
        ...current,
        SUBTITLE:
          "Загрузка не удалась. Выберите файл субтитров в формате .srt.",
      }));
      setStepError(null);
      return;
    }

    setUploadSlotErrors((current) => ({
      ...current,
      [fileType]: undefined,
    }));
    setStepError(null);

    files.forEach((file) => {
      const localId = crypto.randomUUID();
      setUploadedFiles((current) => [
        ...current,
        {
          created_at: new Date().toISOString(),
          filename: file.name,
          id: localId,
          status: "uploading",
          task_id: draftTaskId,
          typeof: fileType,
          updated_at: new Date().toISOString(),
        },
      ]);

      uploadMutation.mutate({
        file,
        fileType,
        localId,
        taskId: draftTaskId,
      });
    });
  }

  const reviewItems = [
    ...buildTaskSummary(reviewParams, selectedTaskType),
    {
      label: "Файлы",
      value:
        uploadedFiles.filter((file) => file.status === "uploaded").length > 0
          ? uploadedFiles
              .filter((file) => file.status === "uploaded")
              .map((file) => `${file.filename} (${file.typeof})`)
              .join(", ")
          : "Файлы ещё не загружены",
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        description="Выберите тип задачи, настройте параметры и отправьте её в обработку."
        eyebrow="Пошаговое создание"
        title="Новая задача"
      />
      <Stepper currentStep={currentStep} steps={steps} />

      {stepError ? (
        <ErrorState description={stepError} title="Невозможно продолжить" />
      ) : null}

      <div className="space-y-6">
        {currentStep === 0 ? (
          <SectionPanel
            description="Выберите режим обработки. Недоступные сценарии помечены как «Скоро»."
            title="Шаг 1. Тип задачи"
          >
            <div className="grid gap-4 md:grid-cols-2">
              {activeTaskTypes.map((taskType) => {
                const config = taskConfigs[taskType];
                const isSelected = selectedTaskType === taskType;

                return (
                  <button
                    className={[
                      "rounded-3xl border p-5 text-left transition",
                      config.disabled
                        ? "cursor-not-allowed border-border bg-surface-elevated opacity-70"
                        : "border-border bg-surface hover:border-accent/40",
                      isSelected ? "border-accent ring-2 ring-accent/20" : "",
                    ].join(" ")}
                    disabled={config.disabled}
                    key={taskType}
                    onClick={() => handleTaskTypeSelect(taskType)}
                    type="button"
                  >
                    <div className="space-y-3">
                      <div className="flex items-start justify-between gap-3">
                        <h2 className="text-lg font-semibold text-text-primary">
                          {config.title}
                        </h2>
                        {config.disabled ? (
                          <span className="rounded-full bg-warning/15 px-3 py-1 text-xs font-semibold text-warning">
                            Скоро
                          </span>
                        ) : null}
                      </div>
                      <p className="text-sm leading-6 text-text-secondary">
                        {config.description}
                      </p>
                      {!config.disabled ? (
                        <p className="text-sm font-medium text-text-muted">
                          Требуется: {describeFileRules(taskType)}
                        </p>
                      ) : null}
                    </div>
                  </button>
                );
              })}
            </div>
          </SectionPanel>
        ) : null}

        {!isCuttingTask && currentStep === 1 ? (
          <SectionPanel
            description="Заполните параметры перед переходом к загрузке файлов."
            title="Шаг 2. Параметры"
          >
            <div className="space-y-5">
              <div className="rounded-2xl bg-surface-elevated p-4 text-sm text-text-secondary">
                Выбрано:{" "}
                <span className="font-medium">
                  {formatTaskTypeLabel(selectedTaskType)}
                </span>
                {isLocked
                  ? " · задача уже создана, параметры заблокированы"
                  : ""}
              </div>

              {selectedTaskType === "SUBTITLING" ? (
                <label className="block space-y-2">
                  <span className="text-sm font-medium text-text-primary">
                    Размер шрифта
                  </span>
                  <Input
                    disabled={isLocked}
                    type="number"
                    {...form.register("font_size", { valueAsNumber: true })}
                  />
                  <FieldError
                    message={form.formState.errors.font_size?.message}
                  />
                </label>
              ) : null}

              {selectedTaskType === "COMPRESSION" ? (
                <label className="block space-y-2">
                  <span className="text-sm font-medium text-text-primary">
                    Профиль сжатия
                  </span>
                  <select
                    className="h-11 w-full rounded-2xl border border-border bg-surface px-4 text-sm text-text-primary outline-none"
                    disabled={isLocked}
                    {...form.register("level")}
                  >
                    {compressLevelOptions.map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                  <FieldError message={form.formState.errors.level?.message} />
                </label>
              ) : null}

              {selectedTaskType === "CONVERTATION" ? (
                <label className="block space-y-2">
                  <span className="text-sm font-medium text-text-primary">
                    Формат результата
                  </span>
                  <select
                    className="h-11 w-full rounded-2xl border border-border bg-surface px-4 text-sm text-text-primary outline-none"
                    disabled={isLocked}
                    {...form.register("to_format")}
                  >
                    {videoFormatOptions.map((option) => (
                      <option key={option} value={option}>
                        {option.toUpperCase()}
                      </option>
                    ))}
                  </select>
                  <FieldError
                    message={form.formState.errors.to_format?.message}
                  />
                </label>
              ) : null}

              {selectedTaskType === "VIDEO_JOINING" ? (
                <div className="rounded-2xl bg-surface-elevated p-4 text-sm leading-6 text-text-secondary">
                  Дополнительные параметры не требуются. На следующем шаге
                  загрузите минимум два видеофайла и соблюдайте нужный порядок.
                </div>
              ) : null}
            </div>
          </SectionPanel>
        ) : null}

        {(!isCuttingTask && currentStep === 2) ||
        (isCuttingTask && currentStep === 1) ? (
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
                    onFiles={(files) => queueFiles("VIDEO", files)}
                    status={getUploadSlotStatus("VIDEO")}
                    statusMessage={uploadSlotErrors.VIDEO}
                  />
                  <FileDropzone
                    accept={subtitleFileExtension}
                    description="Отдельный обязательный файл субтитров."
                    disabled={isUploadSlotLocked("SUBTITLE")}
                    label="Субтитры"
                    onFiles={(files) => queueFiles("SUBTITLE", files)}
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
                  onFiles={(files) => queueFiles("VIDEO", files)}
                  status={getUploadSlotStatus("VIDEO")}
                  statusMessage={uploadSlotErrors.VIDEO}
                />
              ) : null}

              {selectedTaskType === "VIDEO_JOINING" ? (
                <FileDropzone
                  description="Выберите минимум два видеофайла. Порядок выбора влияет на итоговый результат."
                  label="Видео для склейки"
                  multiple
                  onFiles={(files) => queueFiles("VIDEO", files)}
                />
              ) : null}

              {selectedTaskType === "VIDEO_CUTTING" ? (
                <div className="space-y-4">
                  <FileDropzone
                    description="Ровно один входной видеофайл. После загрузки анализ запускается автоматически."
                    disabled={cuttingFileLocked || isUploadSlotLocked("VIDEO")}
                    label="Видео"
                    onFiles={(files) => queueFiles("VIDEO", files)}
                    status={getUploadSlotStatus("VIDEO")}
                    statusMessage={uploadSlotErrors.VIDEO}
                  />
                  {uploadedFiles.some((file) => file.status === "uploaded") ? (
                    <Card className="p-4">
                      <div className="space-y-2 text-sm">
                        <div className="font-medium text-text-primary">
                          Анализ файла
                        </div>
                        {startAnalysisMutation.isPending ? (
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
                            Видео анализируется, это может занять несколько
                            секунд.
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
                {uploadedFiles.length === 0 ? (
                  <Card className="p-4 text-sm text-text-secondary">
                    Загруженные файлы появятся здесь.
                  </Card>
                ) : (
                  uploadedFiles.map((file) => (
                    <Card className="p-4" key={file.id}>
                      <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
                        <div>
                          <div className="text-sm font-medium text-text-primary">
                            {file.filename}
                          </div>
                          <div className="text-sm text-text-secondary">
                            {file.typeof}
                          </div>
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
                  ))
                )}
              </div>
            </div>
          </SectionPanel>
        ) : null}

        {isCuttingTask && currentStep === 2 ? (
          <SectionPanel
            description="Выберите диапазон обрезки. При переходе на проверку диапазон будет сохранён автоматически."
            title="Шаг 3. Диапазон"
          >
            <div className="space-y-6">
              <Card className="space-y-4 p-5">
                <div className="grid gap-4 md:grid-cols-4">
                  <div className="rounded-2xl bg-surface-elevated p-4 text-sm">
                    <div className="text-text-secondary">
                      Длительность видео
                    </div>
                    <div className="mt-2 font-medium text-text-primary">
                      {analysisDurationSeconds === null
                        ? "Недоступно"
                        : formatDurationLabel(analysisDurationSeconds)}
                    </div>
                  </div>
                  <div className="rounded-2xl bg-surface-elevated p-4 text-sm">
                    <div className="text-text-secondary">Начало</div>
                    <div className="mt-2 font-medium text-text-primary">
                      {cuttingRange === null
                        ? "Недоступно"
                        : formatCuttingTime(cuttingRange.start)}
                    </div>
                  </div>
                  <div className="rounded-2xl bg-surface-elevated p-4 text-sm">
                    <div className="text-text-secondary">Конец</div>
                    <div className="mt-2 font-medium text-text-primary">
                      {cuttingRange === null
                        ? "Недоступно"
                        : formatCuttingTime(cuttingRange.end)}
                    </div>
                  </div>
                  <div className="rounded-2xl bg-surface-elevated p-4 text-sm">
                    <div className="text-text-secondary">
                      Длительность фрагмента
                    </div>
                    <div className="mt-2 font-medium text-text-primary">
                      {cuttingRange === null
                        ? "Недоступно"
                        : formatCuttingTime(
                            cuttingRange.end - cuttingRange.start,
                          )}
                    </div>
                  </div>
                </div>

                <div className="space-y-4">
                  <label className="block space-y-2">
                    <span className="text-sm font-medium text-text-primary">
                      Начало диапазона
                    </span>
                    <input
                      className="h-2 w-full cursor-pointer appearance-none rounded-full bg-surface-elevated"
                      max={analysisDurationSeconds ?? 0}
                      min={0}
                      onChange={(event) => {
                        updateCuttingRange("start", Number(event.target.value));
                      }}
                      step={cuttingInputStepSeconds}
                      type="range"
                      value={cuttingRange?.start ?? 0}
                    />
                  </label>

                  <label className="block space-y-2">
                    <span className="text-sm font-medium text-text-primary">
                      Конец диапазона
                    </span>
                    <input
                      className="h-2 w-full cursor-pointer appearance-none rounded-full bg-surface-elevated"
                      max={analysisDurationSeconds ?? 0}
                      min={0}
                      onChange={(event) => {
                        updateCuttingRange("end", Number(event.target.value));
                      }}
                      step={cuttingInputStepSeconds}
                      type="range"
                      value={cuttingRange?.end ?? 0}
                    />
                  </label>
                </div>

                <div className="grid gap-4 md:grid-cols-2">
                  <label className="block space-y-2">
                    <span className="text-sm font-medium text-text-primary">
                      Начало
                    </span>
                    <Input
                      inputMode="decimal"
                      onBlur={() => normalizeCuttingInput("start")}
                      onChange={(event) =>
                        handleCuttingInputChange("start", event.target.value)
                      }
                      onFocus={() => setFocusedCuttingField("start")}
                      type="text"
                      value={cuttingInputValues.start}
                    />
                    <FieldError message={cuttingInputErrors.start} />
                  </label>
                  <label className="block space-y-2">
                    <span className="text-sm font-medium text-text-primary">
                      Конец
                    </span>
                    <Input
                      inputMode="decimal"
                      onBlur={() => normalizeCuttingInput("end")}
                      onChange={(event) =>
                        handleCuttingInputChange("end", event.target.value)
                      }
                      onFocus={() => setFocusedCuttingField("end")}
                      type="text"
                      value={cuttingInputValues.end}
                    />
                    <FieldError message={cuttingInputErrors.end} />
                  </label>
                </div>
              </Card>
            </div>
          </SectionPanel>
        ) : null}

        {currentStep === 3 ? (
          <SectionPanel
            description="Проверьте итоговую конфигурацию перед отправкой в очередь."
            title="Шаг 4. Проверка и отправка"
          >
            <div className="space-y-6">
              <SummaryList items={reviewItems} />
              <Button
                disabled={readyMutation.isPending || !draftTaskId}
                onClick={() => {
                  if (draftTaskId) {
                    readyMutation.mutate(draftTaskId);
                  }
                }}
              >
                {readyMutation.isPending
                  ? "Отправляем..."
                  : "Отправить в обработку"}
              </Button>
              {readyMutation.isError ? (
                <div className="rounded-2xl bg-error/10 px-4 py-3 text-sm text-error">
                  Не удалось отправить задачу в обработку.
                </div>
              ) : null}
            </div>
          </SectionPanel>
        ) : null}
        <div className="flex flex-wrap gap-3">
          <Button
            disabled={currentStep === 0 || readyMutation.isPending}
            onClick={handleBack}
            variant="secondary"
          >
            Назад
          </Button>
          {currentStep < steps.length - 1 ? (
            <Button
              disabled={
                createTaskMutation.isPending ||
                uploadMutation.isPending ||
                updateParamsMutation.isPending
              }
              onClick={() => {
                void handleNext();
              }}
            >
              {createTaskMutation.isPending
                ? "Создаём задачу..."
                : updateParamsMutation.isPending
                  ? "Сохраняем диапазон..."
                  : "Далее"}
            </Button>
          ) : null}
        </div>
      </div>
    </div>
  );
}
