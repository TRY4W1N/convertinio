from aiogram.fsm.state import State, StatesGroup


class SubtitlingStates(StatesGroup):
    waiting_video = State()
    waiting_subtitles = State()
    confirm = State()
