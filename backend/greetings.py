from datetime import date

from . import config, repository


def open_chat(day: date):
    character = config.character
    greeting = character.returning if repository.recent_messages(1) else character.first
    return repository.save_greeting(day, greeting)
