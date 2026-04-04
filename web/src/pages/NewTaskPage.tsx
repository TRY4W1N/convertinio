import { useMemo, useState } from "react";

import { useMutation } from "@tanstack/react-query";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { useNavigate } from "react-router-dom";

import {
  createTask,
  markTaskReady,
  uploadTaskFile,
} from "@/features/tasks/api/tasks";
import {
  activeTaskTypes,
  compressLevelOptions,
  taskConfigs,
  videoFormatOptions,
} from "@/features/tasks/config/task-config";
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
  TaskType,
  UploadedTaskFile,
} from "@/shared/api/contracts";
import { isAPIError } from "@/shared/lib/errors";
import { formatTaskTypeLabel } from "@/shared/lib/format";
import { Button } from "@/shared/ui/Button";
import { Card } from "@/shared/ui/Card";
import { ErrorState } from "@/shared/ui/ErrorState";
import { FieldError } from "@/shared/ui/FieldError";
import { FileDropzone } from "@/shared/ui/FileDropzone";
import { Input } from "@/shared/ui/Input";
import { PageHeader } from "@/shared/ui/PageHeader";
import { SectionPanel } from "@/shared/ui/SectionPanel";
import { Stepper } from "@/shared/ui/Stepper";
import { SummaryList } from "@/shared/ui/SummaryList";

const steps = ["Тип задачи", "Параметры", "Файлы", "Проверка"];

export function NewTaskPage() {
  const navigate = useNavigate();
  const [currentStep, setCurrentStep] = useState(0);
  const [draftTaskId, setDraftTaskId] = useState<string | null>(null);
  const [uploadedFiles, setUploadedFiles] = useState<UploadedTaskFile[]>([]);
  const [stepError, setStepError] = useState<string | null>(null);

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
  const currentConfig = taskConfigs[selectedTaskType];
  const isLocked = draftTaskId !== null;
  const currentParams = useMemo(
    () =>
      buildTaskCreatePayload(selectedTaskType, {
        font_size: form.getValues("font_size"),
        level: form.getValues("level"),
        to_format: form.getValues("to_format"),
      }),
    [form, selectedTaskType],
  );

  const createTaskMutation = useMutation({
    mutationFn: createTask,
    onSuccess: (response) => {
      setDraftTaskId(response.id);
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
    },
    onError: (error, variables) => {
      const message =
        isAPIError(error) && error.detail === "invalid_operation"
          ? "Текущая задача не принимает этот файл на данном шаге."
          : "Не удалось загрузить файл.";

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

  function handleTaskTypeSelect(taskType: TaskType) {
    if (taskConfigs[taskType].disabled || isLocked) {
      return;
    }

    form.setValue("taskType", taskType, { shouldValidate: true });
    setStepError(null);
  }

  async function handleNext() {
    setStepError(null);

    if (currentStep === 0) {
      if (currentConfig.disabled) {
        setStepError("Этот тип задачи пока недоступен в web-клиенте.");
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

      if (!draftTaskId) {
        const payload = buildTaskCreatePayload(
          selectedTaskType,
          form.getValues(),
        );
        createTaskMutation.mutate(
          {
            params: payload,
            type: selectedTaskType,
          },
          {
            onSuccess: (response) => {
              setDraftTaskId(response.id);
              setCurrentStep(2);
            },
            onError: () => {
              setStepError("Не удалось создать черновик задачи.");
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

  function queueFiles(fileType: FileType, files: FileList | null) {
    if (!draftTaskId || !files) {
      return;
    }

    Array.from(files).forEach((file) => {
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
    ...buildTaskSummary(currentParams, selectedTaskType),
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
    {
      label: "Черновик",
      value: draftTaskId ?? "ещё не создан",
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        description="Пошаговый flow ведёт от выбора типа до отправки задачи в обработку."
        eyebrow="Guided flow"
        title="Новая задача"
      />
      <Stepper currentStep={currentStep} steps={steps} />

      {stepError ? (
        <ErrorState description={stepError} title="Невозможно продолжить" />
      ) : null}

      <div className="grid gap-6 xl:grid-cols-[1.4fr_0.8fr]">
        <div className="space-y-6">
          {currentStep === 0 ? (
            <SectionPanel
              description="Выберите режим обработки. Недоступные сценарии сразу помечены как Soon."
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
                      disabled={config.disabled || isLocked}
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
                              Soon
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

          {currentStep === 1 ? (
            <SectionPanel
              description="Параметры валидируются до создания черновика на backend."
              title="Шаг 2. Параметры"
            >
              <div className="space-y-5">
                <div className="rounded-2xl bg-surface-elevated p-4 text-sm text-text-secondary">
                  Выбрано:{" "}
                  <span className="font-medium">
                    {formatTaskTypeLabel(selectedTaskType)}
                  </span>
                  {isLocked
                    ? " · черновик уже создан, параметры заблокированы"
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
                    <FieldError
                      message={form.formState.errors.level?.message}
                    />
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
                    загрузите минимум два видеофайла и соблюдайте нужный
                    порядок.
                  </div>
                ) : null}
              </div>
            </SectionPanel>
          ) : null}

          {currentStep === 2 ? (
            <SectionPanel
              description="Файлы загружаются по одному. Сначала создаётся серверный черновик задачи, затем к нему прикрепляются файлы."
              title="Шаг 3. Файлы"
            >
              <div className="space-y-4">
                {selectedTaskType === "SUBTITLING" ? (
                  <div className="grid gap-4 md:grid-cols-2">
                    <FileDropzone
                      description="Ровно один входной видеофайл."
                      label="Видео"
                      onChange={(event) =>
                        queueFiles("VIDEO", event.target.files)
                      }
                    />
                    <FileDropzone
                      description="Отдельный обязательный файл субтитров."
                      label="Субтитры"
                      onChange={(event) =>
                        queueFiles("SUBTITLE", event.target.files)
                      }
                    />
                  </div>
                ) : null}

                {selectedTaskType === "COMPRESSION" ||
                selectedTaskType === "CONVERTATION" ? (
                  <FileDropzone
                    description="Ровно один входной видеофайл."
                    label="Видео"
                    onChange={(event) =>
                      queueFiles("VIDEO", event.target.files)
                    }
                  />
                ) : null}

                {selectedTaskType === "VIDEO_JOINING" ? (
                  <FileDropzone
                    description="Выберите минимум два видеофайла. Порядок выбора влияет на итоговый результат."
                    label="Видео для склейки"
                    multiple
                    onChange={(event) =>
                      queueFiles("VIDEO", event.target.files)
                    }
                  />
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
                    Не удалось перевести задачу в состояние ready.
                  </div>
                ) : null}
              </div>
            </SectionPanel>
          ) : null}
        </div>

        <div className="space-y-6">
          <SectionPanel
            description="Сводка обновляется по мере прохождения wizard."
            title="Текущее состояние"
          >
            <SummaryList
              items={[
                {
                  label: "Тип задачи",
                  value: formatTaskTypeLabel(selectedTaskType),
                },
                {
                  label: "Требуемые файлы",
                  value: describeFileRules(selectedTaskType) || "Недоступно",
                },
                {
                  label: "Загружено файлов",
                  value: String(
                    uploadedFiles.filter((file) => file.status === "uploaded")
                      .length,
                  ),
                },
                {
                  label: "Черновик backend",
                  value: draftTaskId ?? "ещё не создан",
                },
              ]}
            />
          </SectionPanel>

          <div className="flex flex-wrap gap-3">
            <Button
              disabled={currentStep === 0 || readyMutation.isPending}
              onClick={handleBack}
              variant="secondary"
            >
              Назад
            </Button>
            {currentStep < 3 ? (
              <Button
                disabled={
                  createTaskMutation.isPending || uploadMutation.isPending
                }
                onClick={() => {
                  void handleNext();
                }}
              >
                {currentStep === 1 &&
                !draftTaskId &&
                createTaskMutation.isPending
                  ? "Создаём черновик..."
                  : "Далее"}
              </Button>
            ) : null}
          </div>
        </div>
      </div>
    </div>
  );
}
