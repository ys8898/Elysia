from . import provider, repository


def chat(text: str):
    recent = repository.recent_messages(12)
    user = {'role': 'user', 'content': text}
    answer = provider.reply([*recent, user])
    return repository.save_turn(user, {'role': 'assistant', 'content': answer})
