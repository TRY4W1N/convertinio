from enum import Enum


class TaskType(Enum):
    CONVERTATION = "CONVERTATION"
    COMPRESSION = "COMPRESSION"
    SUBTITLING = "SUBTITLING"
    VIDEO_JOINING = "VIDEO_JOINING"
    VIDEO_CUTTING = "VIDEO_CUTTING"


class CompressLevel(Enum):
    LIGHT = "LIGHT"
    MODERATE = "MODERATE"
    MEDIUM = "MEDIUM"
    STRONG = "STRONG"
    ULTRA = "ULTRA"


class VideoFormat(str, Enum):
    MP4 = "mp4"
    MKV = "mkv"
    AVI = "avi"
    MOV = "mov"
    FLV = "flv"
    WEBM = "webm"
    WMV = "wmv"
    MPEG = "mpeg"
    MPG = "mpg"
    GP3 = "3gp"
    OGV = "ogv"
    TS = "ts"
    M2TS = "m2ts"
    VOB = "vob"
    F4V = "f4v"
    MXF = "mxf"
    ASF = "asf"
    RM = "rm"
    RMVB = "rmvb"
    DV = "dv"
    GIF = "gif"
    APNG = "apng"
