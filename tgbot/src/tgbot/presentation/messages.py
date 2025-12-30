from common.domain.enums import TaskType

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
ONLY_SUBTITLING_TEXT = "Пока поддерживается только «Субтитры»."
VIDEO_REQUEST_TEXT = "Отправь видеофайл 🎥"
VIDEO_REQUIRED_TEXT = "Нужно видео 🎬 Пришли видеофайл."
SUBTITLES_REQUEST_TEXT = "Теперь отправь файл субтитров .srt 📝"
SUBTITLES_REQUIRED_TEXT = "Нужен файл .srt 📄 Отправь документ с расширением .srt."
SUBTITLES_INVALID_TEXT = "Нужен файл .srt 📄 Отправь корректный файл."
CONFIRM_TEXT = "Файлы получены ✅"
SEND_CONFIRM_TEXT = "Отправить задачу на выполнение?"
TASK_SENT_TEXT = "Задача отправлена на выполнение 🚀"
TASK_CANCELED_TEXT = "Задача отменена."
TASK_ID_MISSING_TEXT = "Не найден идентификатор задачи. Начни заново."
TASK_CREATE_ERROR_TEXT = "Не удалось создать задачу. Попробуй позже."
TASK_STATUS_ERROR_TEXT = "Не удалось отправить задачу. Попробуй позже."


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
