from typing import TypedDict

DEFAULT_VCODEC = "h264"
DEFAULT_ACODEC = "aac"

allowed_vcodec = ["h264", "hevc", "vp9", "av1", "prores", "dnxhd"]
allowed_acodec_to_vcodec = {
    "h264": {"aac", "mp3", "ac3", "eac3"},
    "hevc": {"aac", "ac3", "eac3", "alac"},
    "av1": {"opus", "aac"},
    "prores": {"pcm_s16le", "pcm_s24le", "aac", "alac"},
    "dnxhd": {"pcm_s16le", "pcm_s24le", "aac"},
}


class ProfilesLevels(TypedDict):
    profiles: list[str]
    levels: list[str]


class DefaultProfileLevel(TypedDict):
    profile: str | None
    level: str | None


mime_to_ext = {
    "mp4": "mp4",
    "x-msvideo": "avi",
    "x-matroska": "mkv",
    "webm": "webm",
    "quicktime": "mov",
    "x-flv": "flv",
    "x-ms-wmv": "wmv",
    "mpeg": "mpeg",
    "mpg": "mpg",
    "3gpp": "3gp",
    "ogg": "ogv",
    "mp2t": "ts",
    "m2ts": "m2ts",
    "dvd": "vob",
    "x-f4v": "f4v",
    "mxf": "mxf",
    "x-ms-asf": "asf",
    "vnd.rn-realmedia": "rm",
    "vnd.rn-realmedia-vbr": "rmvb",
    "x-dv": "dv",
    "gif": "gif",
    "apng": "apng",
}


allowed_profiles_levels: dict[str, ProfilesLevels] = {
    "h264": {
        "profiles": ["baseline", "main", "high", "high10", "high422", "high444"],
        "levels": [
            "10",
            "1b",
            "11",
            "12",
            "13",
            "20",
            "21",
            "22",
            "30",
            "31",
            "32",
            "40",
            "41",
            "42",
            "50",
            "51",
            "52",
        ],
    },
    "hevc": {
        "profiles": ["main", "main10", "mainstillpicture"],
        "levels": [
            "10",
            "20",
            "21",
            "30",
            "31",
            "40",
            "41",
            "50",
            "51",
            "52",
            "60",
            "61",
            "62",
        ],
    },
    "vp9": {
        "profiles": ["0", "10", "20", "30"],
        "levels": [
            "10",
            "1.1",
            "20",
            "21",
            "30",
            "31",
            "40",
            "41",
            "50",
            "51",
            "60",
            "61",
        ],
    },
    "av1": {
        "profiles": ["main", "high", "professional"],
        "levels": [
            "20",
            "21",
            "22",
            "30",
            "31",
            "32",
            "40",
            "41",
            "42",
            "50",
            "51",
            "52",
            "60",
            "61",
            "62",
            "70",
            "71",
            "72",
        ],
    },
    "prores": {
        "profiles": ["proxy", "lt", "standard", "hq", "4444", "4444xq"],
        "levels": [],
    },
    "dnxhd": {
        "profiles": ["36", "110", "145", "220", "220x"],
        "levels": [],
    },
}

default_profiles_levels: dict[str, DefaultProfileLevel] = {
    "h264": {"profile": "high", "level": "50"},
    "hevc": {"profile": "main", "level": "50"},
    "vp9": {"profile": "0", "level": "31"},
    "av1": {"profile": "main", "level": "40"},
    "prores": {"profile": "hq", "level": None},
    "dnxhd": {"profile": "145", "level": None},
}
