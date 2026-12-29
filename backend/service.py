from datetime import date

from . import provider, repository


def open_chat(day: date):
    if repository.recent_messages(1):
        greeting = '又见面啦♪ 今天有没有哪一刻，让你特别想说给我听？'
    else:
        greeting = '嗨，你来啦♪ 今天，有什么想和我分享的小秘密吗？'
    return repository.save_greeting(day, greeting)


def chat(text: str):
    recent = repository.recent_messages(12)
    user = {'role': 'user', 'content': text}
    answer = provider.reply([*recent, user])
    return repository.save_turn(user, {'role': 'assistant', 'content': answer})
