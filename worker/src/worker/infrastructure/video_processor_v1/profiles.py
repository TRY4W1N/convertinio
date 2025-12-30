from worker.infrastructure.video_processor_v1.const import (
    allowed_profiles_levels,
    default_profiles_levels,
)


def normalize_profile_level(
    *, vcodec: str, profile: str | None, level: str | None
) -> tuple[str | None, str | None]:
    # If target vcodec cannot use current profile/level, fall back to defaults.
    if vcodec not in allowed_profiles_levels:
        return profile, level

    allowed = allowed_profiles_levels[vcodec]

    if profile not in allowed["profiles"]:
        profile = default_profiles_levels[vcodec]["profile"]

    if level not in allowed["levels"]:
        level = default_profiles_levels[vcodec]["level"]

    return profile, level
