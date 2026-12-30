from . import context, provider, repository


def chat(text: str):
    request = context.build(text)
    reply = provider.reply(request)
    used = request.candidates.intersection(reply.used_ids)
    return repository.save_turn(
        request.messages[-1], {'role': 'assistant', 'content': reply.answer}, used
    )
