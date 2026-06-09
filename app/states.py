"""FSM state groups."""
from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class EditStates(StatesGroup):
    waiting_text = State()
    waiting_gif = State()
    waiting_button_text = State()
    waiting_button_url = State()
    waiting_channel_footer = State()
    waiting_inline_links_bulk = State()
    waiting_channel_id_input = State()
    waiting_group_id_input = State()


class OwnBotStates(StatesGroup):
    waiting_token = State()
