from aiogram.fsm.state import State, StatesGroup


class SubtitlingStates(StatesGroup):
    waiting_params_decision = State()
    waiting_font_size = State()
    waiting_video = State()
    waiting_subtitles = State()
    confirm = State()


class CompressionStates(StatesGroup):
    waiting_params_decision = State()
    waiting_level = State()
    waiting_video = State()
    confirm = State()


class ConvertationStates(StatesGroup):
    waiting_params_decision = State()
    waiting_format = State()
    waiting_video = State()
    confirm = State()


class JoinStates(StatesGroup):
    waiting_main_videos = State()
    waiting_join_video_operator = State()
    waiting_join_video = State()
    confirm = State()
