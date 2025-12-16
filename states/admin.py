from aiogram.fsm.state import State, StatesGroup


class GlobalMessage(StatesGroup):
    message = State()


class AddChannel(StatesGroup):
    channel_id = State()


class AddAdmin(StatesGroup):
    admin_id = State()

