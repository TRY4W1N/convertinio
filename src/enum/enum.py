from enum import Enum


class WorkerTask(Enum):
    CONVERTATION="CONVERTATION"
    COMPRESSION="COMPRESSION"
    SUBTITLING="SUBTITLING"
    VIDEO_JOINING="VIDEO_JOINING"
    VIDEO_CUTTING="VIDEO_CUTTING"


class VideoPreset(Enum):
    ULTRAFAST = "ultrafast"
    SUPERFAST = "superfast"
    VERYFAST = "veryfast"
    FASTER = "faster"
    FAST = "fast"
    MEDIUM = "medium"
    SLOW = "slow"
    SLOWER = "slower"
    VERYSLOW = "veryslow"
    PLACEBO = "placebo"