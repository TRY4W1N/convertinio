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
import { CuttingRangeStep } from "@/features/tasks/components/new-task/CuttingRangeStep";
import { FilesStep } from "@/features/tasks/components/new-task/FilesStep";
import { ReviewStep } from "@/features/tasks/components/new-task/ReviewStep";
import { TaskParamsStep } from "@/features/tasks/components/new-task/TaskParamsStep";
import { TaskTypeStep } from "@/features/tasks/components/new-task/TaskTypeStep";
import { taskConfigs } from "@/features/tasks/config/task-config";
import { useTaskFileAnalysis } from "@/features/tasks/hooks/useTaskFileAnalysis";
import {
  buildTaskCreatePayload,
  buildTaskSummary,
  checkFileRules,
  describeFileRules,
} from "@/features/tasks/lib/task-flow";
import {
  buildCuttingRange,
  formatCuttingDurationLabel,
  roundToMilliseconds,
  type CuttingRange,
  type CuttingRangeField,
  validateCuttingRange,
} from "@/features/tasks/lib/video-cutting";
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
import { parseDurationInput } from "@/shared/lib/format";
import { Button } from "@/shared/ui/Button";
import { ErrorState } from "@/shared/ui/ErrorState";
import type { FileDropzoneStatus } from "@/shared/ui/FileDropzone";
import { PageHeader } from "@/shared/ui/PageHeader";
import { Stepper } from "@/shared/ui/Stepper";

const defaultSteps = ["Тип задачи", "Параметры", "Файлы", "Проверка"];
const cuttingSteps = ["Тип задачи", "Файлы", "Диапазон", "Проверка"];
const subtitleFileExtension = ".srt";
let localFileIdCounter = 0;

function isSubtitleFileAllowed(file: File) {
  return file.name.toLowerCase().endsWith(subtitleFileExtension);
}

function createLocalFileId() {
  const browserRandomId = globalThis.crypto?.randomUUID?.();
  if (browserRandomId) {
    return browserRandomId;
  }

  localFileIdCounter += 1;
  return `local-file-${Date.now()}-${localFileIdCounter}`;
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
          : formatCuttingDurationLabel(
              cuttingRange.end,
              cuttingTimeContextSeconds,
            ),
      start:
        focusedCuttingField === "start" || cuttingInputErrors.start
          ? current.start
          : formatCuttingDurationLabel(
              cuttingRange.start,
              cuttingTimeContextSeconds,
            ),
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
    return formatCuttingDurationLabel(value, cuttingTimeContextSeconds);
  }

  function updateCuttingRange(field: CuttingRangeField, value: number) {
    setCuttingRange((current) => {
      if (current === null) {
        return current;
      }
      return buildCuttingRange(
        current,
        field,
        value,
        analysisDurationSeconds ?? current.end,
      );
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
      const localId = createLocalFileId();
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
          <TaskTypeStep
            onSelect={handleTaskTypeSelect}
            selectedTaskType={selectedTaskType}
          />
        ) : null}

        {!isCuttingTask && currentStep === 1 ? (
          <TaskParamsStep
            form={form}
            isLocked={isLocked}
            selectedTaskType={selectedTaskType}
          />
        ) : null}

        {(!isCuttingTask && currentStep === 2) ||
        (isCuttingTask && currentStep === 1) ? (
          <FilesStep
            analysisDurationSeconds={analysisDurationSeconds}
            analysisQuery={analysisQuery}
            cuttingFileLocked={cuttingFileLocked}
            getUploadSlotStatus={getUploadSlotStatus}
            isCuttingTask={isCuttingTask}
            isUploadSlotLocked={isUploadSlotLocked}
            onFiles={queueFiles}
            selectedTaskType={selectedTaskType}
            startAnalysisPending={startAnalysisMutation.isPending}
            subtitleFileExtension={subtitleFileExtension}
            uploadedFiles={uploadedFiles}
            uploadSlotErrors={uploadSlotErrors}
          />
        ) : null}

        {isCuttingTask && currentStep === 2 ? (
          <CuttingRangeStep
            analysisDurationSeconds={analysisDurationSeconds}
            cuttingInputErrors={cuttingInputErrors}
            cuttingInputValues={cuttingInputValues}
            cuttingRange={cuttingRange}
            formatCuttingTime={formatCuttingTime}
            onInputBlur={normalizeCuttingInput}
            onInputChange={handleCuttingInputChange}
            onInputFocus={setFocusedCuttingField}
            onRangeChange={updateCuttingRange}
          />
        ) : null}

        {currentStep === 3 ? (
          <ReviewStep
            draftTaskId={draftTaskId}
            isReadyError={readyMutation.isError}
            isReadyPending={readyMutation.isPending}
            onReady={(taskId) => readyMutation.mutate(taskId)}
            reviewItems={reviewItems}
          />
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
