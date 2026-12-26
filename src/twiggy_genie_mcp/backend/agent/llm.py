import asyncio
import logging

import httpx2

from ..core.config import settings

logger=logging.getLogger(__name__)

PROVIDERS={
    "openrouter":("https://openrouter.ai/api/v1/chat/completions",settings.openrouter_api_key),
    "groq":("https://api.groq.com/openai/v1/chat/completions",settings.groq_api_key),
}

#per-minute limits clear quickly, so two more rounds are worth a short wait
RETRY_WAIT_SECONDS=20


class LLMUnavailable(Exception):
    pass


def available_models()->list[tuple[str,str]]:
    pairs=[tuple(entry.strip().split("|")) for entry in settings.llm_models.split(",")]
    return [(provider,model) for provider,model in pairs if PROVIDERS[provider][1]]


async def ask_llm(messages:list[dict],tools:list[dict])->tuple[dict,dict]:
    """Returns (assistant message, {"model","input_tokens","output_tokens"})."""
    async with httpx2.AsyncClient(timeout=60) as http:
        for attempt in range(3):
            if attempt:
                await asyncio.sleep(RETRY_WAIT_SECONDS)

            for provider,model in available_models():
                url,key=PROVIDERS[provider]
                status=None

                try:
                    response=await http.post(
                        url,
                        headers={"Authorization":f"Bearer {key}"},
                        json={
                            "model":model,
                            "messages":messages,
                            "tools":tools,
                            "temperature":0,
                            "max_tokens":1500,
                        },
                    )
                    status=response.status_code
                    body=response.json()
                    message=body["choices"][0]["message"]
                #a timeout, an error page or an error body: try the next model
                except (httpx2.HTTPError,ValueError,LookupError,TypeError) as error:
                    logger.warning("%s failed: %s %s",model,status,type(error).__name__)
                    continue

                if not message.get("content") and not message.get("tool_calls"):
                    logger.warning("%s returned an empty message",model)
                    continue

                usage=body.get("usage") or {}
                return message,{
                    "model":model,
                    "input_tokens":usage.get("prompt_tokens",0),
                    "output_tokens":usage.get("completion_tokens",0),
                }

    raise LLMUnavailable
