import type {
  CompressLevel,
  FileType,
  TaskType,
  VideoFormat,
} from "@/shared/api/contracts";

export const compressLevelOptions: CompressLevel[] = [
  "LIGHT",
  "MODERATE",
  "MEDIUM",
  "STRONG",
  "ULTRA",
  "SHAKAL",
];

export const videoFormatOptions: VideoFormat[] = [
  "mp4",
  "mkv",
  "avi",
  "mov",
  "flv",
  "webm",
  "wmv",
  "mpeg",
  "gif",
];

export type FileRule = {
  type: FileType;
  min: number;
  max?: number;
  label: string;
};

export type TaskConfig = {
  title: string;
  description: string;
  disabled?: boolean;
  defaults: {
    font_size?: number;
    level?: CompressLevel;
    to_format?: VideoFormat;
  };
  fileRules: FileRule[];
};

export const taskConfigs: Record<TaskType, TaskConfig> = {
  COMPRESSION: {
    defaults: {
      level: "MODERATE",
    },
    description:
      "Уменьшить размер итогового видео с выбранным профилем качества.",
    fileRules: [
      {
        label: "1 видеофайл",
        max: 1,
        min: 1,
        type: "VIDEO",
      },
    ],
    title: "Сжатие",
  },
  CONVERTATION: {
    defaults: {
      to_format: "mp4",
    },
    description: "Сконвертировать видео в другой формат.",
    fileRules: [
      {
        label: "1 видеофайл",
        max: 1,
        min: 1,
        type: "VIDEO",
      },
    ],
    title: "Конвертация",
  },
  SUBTITLING: {
    defaults: {
      font_size: 20,
    },
    description: "Наложить субтитры на видео с контролем размера шрифта.",
    fileRules: [
      {
        label: "1 видеофайл",
        max: 1,
        min: 1,
        type: "VIDEO",
      },
      {
        label: "1 файл субтитров",
        max: 1,
        min: 1,
        type: "SUBTITLE",
      },
    ],
    title: "Субтитры",
  },
  VIDEO_CUTTING: {
    defaults: {},
    description: "Вырезать нужный фрагмент видео после анализа длительности.",
    fileRules: [
      {
        label: "1 видеофайл",
        max: 1,
        min: 1,
        type: "VIDEO",
      },
    ],
    title: "Нарезка видео",
  },
  VIDEO_JOINING: {
    defaults: {},
    description:
      "Склеить несколько видео в один результат. Порядок выбранных файлов сохраняется.",
    fileRules: [
      {
        label: "Минимум 2 видеофайла",
        min: 2,
        type: "VIDEO",
      },
    ],
    title: "Склейка видео",
  },
};

export const activeTaskTypes: TaskType[] = [
  "SUBTITLING",
  "COMPRESSION",
  "CONVERTATION",
  "VIDEO_JOINING",
  "VIDEO_CUTTING",
];
