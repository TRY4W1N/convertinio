import { z } from "zod";

const taskTypeSchema = z.enum([
  "SUBTITLING",
  "COMPRESSION",
  "CONVERTATION",
  "VIDEO_JOINING",
  "VIDEO_CUTTING",
]);

const compressLevelSchema = z.enum([
  "LIGHT",
  "MODERATE",
  "MEDIUM",
  "STRONG",
  "ULTRA",
  "SHAKAL",
]);

const videoFormatSchema = z.enum([
  "mp4",
  "mkv",
  "avi",
  "mov",
  "flv",
  "webm",
  "wmv",
  "mpeg",
  "gif",
]);

export const taskWizardSchema = z
  .object({
    font_size: z.number().int().min(1).max(100).optional(),
    level: compressLevelSchema.optional(),
    taskType: taskTypeSchema,
    to_format: videoFormatSchema.optional(),
  })
  .superRefine((value, ctx) => {
    if (value.taskType === "SUBTITLING" && value.font_size === undefined) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message: "Укажите размер шрифта",
        path: ["font_size"],
      });
    }

    if (value.taskType === "COMPRESSION" && value.level === undefined) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message: "Выберите профиль сжатия",
        path: ["level"],
      });
    }

    if (value.taskType === "CONVERTATION" && value.to_format === undefined) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message: "Выберите итоговый формат",
        path: ["to_format"],
      });
    }
  });

export type TaskWizardFormValues = z.infer<typeof taskWizardSchema>;
