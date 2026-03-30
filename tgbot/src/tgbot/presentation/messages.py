from common.domain.enums import TaskType

from tgbot.presentation.formatting import mono

SEND_TASK_TEXT = "Отправить"
CANCEL_TASK_TEXT = "Отменить"
SEND_TASK_LABEL = f"{SEND_TASK_TEXT} ✅"
CANCEL_TASK_LABEL = f"{CANCEL_TASK_TEXT} ❌"
MENU_TEXT = "Выбрать задачу 🔄"

TASK_TYPE_LABELS: dict[TaskType, str] = {
    TaskType.CONVERTATION: "Конвертация 🔄",
    TaskType.COMPRESSION: "Сжатие 📦",
    TaskType.SUBTITLING: "Субтитры 🎬",
    TaskType.VIDEO_JOINING: "Склейка видео 🎞️",
    TaskType.VIDEO_CUTTING: "Нарезка видео ✂️",
}

GREETING_TEXT = "Привет! Выбери тип задачи 👇"
ALREADY_REGISTERED_TEXT = "С возвращением! Выбери тип задачи 👇"
UNSUPPORTED_TASK_TEXT = (
    "Пока поддерживаются «Субтитры», «Сжатие», «Конвертация» и «Склейка видео». 🔧"
)
TASK_NOT_IMPLEMENTED_TEXT = "Эта задача пока не реализована. Выбери другую 👇"
VIDEO_REQUEST_TEXT = "Отправь видеофайл 🎥"
VIDEO_REQUIRED_TEXT = "Нужно видео 🎬 Пришли видеофайл."
SUBTITLES_REQUEST_TEXT = (
    f"Теперь отправь файл субтитров {mono('.srt')} или {mono('.txt')} 📝"
)
SUBTITLES_REQUIRED_TEXT = (
    f"Нужен файл {mono('.srt')} или {mono('.txt')} 📄 "
    f"Отправь документ с расширением {mono('.srt')} или {mono('.txt')}."
)
SUBTITLES_INVALID_TEXT = (
    f"Нужен файл {mono('.srt')} или {mono('.txt')} 📄 Отправь корректный файл."
)
CONFIRM_TEXT = "Файлы получены ✅"
SEND_CONFIRM_TEXT = "Отправить задачу на выполнение? 📤"
TASK_SENT_TEXT = "Задача отправлена 🚀\nЯ напишу тебе о результатах ⏰"
TASK_CANCELED_TEXT = "Задача отменена. ❌"
TASK_ID_MISSING_TEXT = "Не найден идентификатор задачи ⚠️\nПопробуй заново 🔄"
TASK_CREATE_ERROR_TEXT = "Не удалось создать задачу ⚠️\nПопробуй заново 🔄"
TASK_STATUS_ERROR_TEXT = "Не удалось отправить задачу ⚠️\nПопробуй заново 🔄"
TASK_FILE_TOO_LARGE_TEXT = "Файл слишком большой для обработки ⚠️"
SERVICE_UNAVAILABLE_TEXT = "Сервис временно недоступен ⚠️"
UNKNOWN_MESSAGE_TEXT = (
    "Не понял сообщение 🤡\nВоспользуйся командой /start и попробуй снова!"
)
PARAMS_KEEP_DEFAULT_TEXT = "Оставить по умолчанию ✅"
PARAMS_CHANGE_TEXT = "Изменить ⚙️"
PARAMS_DEFAULTS_TEXT = (
    "Параметры по умолчанию:\n\n{params}\n\nХочешь изменить параметры? 👀"
)
FONT_SIZE_REQUEST_TEXT = "Укажи размер шрифта (от 1 до 100) 👀"
FONT_SIZE_INVALID_TEXT = "Размер шрифта должен быть числом от 1 до 100 ⚠️"
COMPRESSION_LEVEL_REQUEST_TEXT = "Выбери уровень сжатия:"
COMPRESSION_LEVEL_INVALID_TEXT = "Нужен уровень сжатия из списка кнопок ⚠️"
CONVERTATION_FORMAT_REQUEST_TEXT = "Выбери формат конвертации:"
CONVERTATION_FORMAT_INVALID_TEXT = "Нужен формат из списка кнопок ⚠️"
UNAUTHORIZED_TEXT = (
    "Не удалось авторизоваться. 🔒\n\nВоспользуйся командой /start и попробуй снова!"  # noqa: E501
)

PARAM_LABELS: dict[str, str] = {
    "font_size": "Размер шрифта",
    "level": "Уровень сжатия",
    "to_format": "Итоговый формат",
}

JOIN_SEND_MAIN_VIDEOS_TEXT = "Отправьте видео, которое будет эталонным по параметрам"
JOIN_SEND_VIDEO_LIST_TEXT = "Отправляйте видео в порядке присоединения к первому видео"
JOIN_SEND_VIDEO_TEXT = "Отправьте видео для присоединения"
JOIN_MORE_VIDEO_TEXT = "Добавить ещё видео"
JOIN_OPERATOR_INVALID_TEXT = (
    "Используй кнопки ниже: добавь ещё видео или отправь задачу ⚠️"
)


def task_type_labels() -> list[str]:
    return [TASK_TYPE_LABELS.get(task_type, task_type.value) for task_type in TaskType]


def task_type_from_label(label: str) -> TaskType | None:
    for task_type, task_label in TASK_TYPE_LABELS.items():
        if label == task_label:
            return task_type
    for task_type in TaskType:
        if label == task_type.value:
            return task_type
    return None


def format_params(params: list[tuple[str, str | int]]) -> str:
    lines = [
        f"{mono(PARAM_LABELS.get(key, key))}: {mono(str(value))}"
        for key, value in params
    ]
    return "\n".join(lines)
