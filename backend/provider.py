import httpx
from pydantic import BaseModel, Field, ValidationError

from . import config


class ModelError(Exception):
    def __init__(self, status, detail):
        super().__init__(detail)
        self.status = status


class Reply(BaseModel, strict=True, str_strip_whitespace=True):
    answer: str = Field(min_length=1)
    used_ids: list[int] = Field(default_factory=list)


def reply(context):
    if config.demo_mode():
        sad = any(word in context.messages[-1]['content'] for word in ('难过', '累', '烦'))
        return Reply(answer=config.character.comfort if sad else config.character.demo)
    raw = complete(context.system, context.messages, structured=bool(context.candidates))
    if not context.candidates:
        return Reply(answer=raw)
    try:
        return Reply.model_validate_json(raw)
    except ValidationError:
        raise ModelError(502, '模型回复格式异常，请重试。') from None


def complete(system, context, *, structured=False):
    payload = {'model': config.model, 'messages': [
        {'role': 'system', 'content': system}, *context
    ]}
    if structured:
        payload['response_format'] = {'type': 'json_object'}
    try:
        response = httpx.post('https://api.siliconflow.cn/v1/chat/completions',
                              headers={'Authorization': f'Bearer {config.key}'},
                              json=payload,
                              timeout=60)
        response.raise_for_status()
        answer = response.json()['choices'][0]['message']['content']
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError()
        return answer
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        raise ModelError(502, f'硅基流动返回 HTTP {status}，请稍后重试。') from None
    except httpx.TimeoutException:
        raise ModelError(504, '等待模型回复超时，请重试。') from None
    except httpx.RequestError:
        raise ModelError(502, '服务器无法连接硅基流动，请检查网络代理和证书。') from None
    except (KeyError, IndexError, TypeError, ValueError):
        raise ModelError(502, '模型暂时无法回复，请检查配置或重试。') from None
