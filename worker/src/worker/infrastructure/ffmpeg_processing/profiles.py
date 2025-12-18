from worker.src.worker.infrastructure.ffmpeg_processing.const import (
    allowed_profiles_levels,
    default_profiles_levels,
)


def normalize_profile_level(
    *, vcodec: str, profile: str | None, level: str | None
) -> tuple[str | None, str | None]:
    "if target vcodec cant use current profile and level we take default"
    if vcodec not in allowed_profiles_levels:
        return profile, level

    allowed = allowed_profiles_levels[vcodec]

    if profile not in allowed["profiles"]:
        profile = default_profiles_levels[vcodec]["profile"]

    if level not in allowed["levels"]:
        level = default_profiles_levels[vcodec]["level"]

    return profile, level
