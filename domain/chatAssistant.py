import os

import anthropic

from domain.collectDataAlphaV import redactKey
from domain.config import ALPHAVANTAGE_API_KEY

MODEL = 'claude-sonnet-5'
MAX_TOKENS = 4096
MCP_URL = f'https://mcp.alphavantage.co/mcp?apikey={ALPHAVANTAGE_API_KEY}'
MCP_BETA = 'mcp-client-2025-11-20'
SYSTEM_PROMPT = (
    'You are a financial research assistant embedded in Stockify, '
    'a desktop stock analysis tool. You can look up live market '
    'data, company fundamentals, and other financial information '
    'via the connected Alpha Vantage tools. Keep answers concise '
    'and cite the figures you pull.'
)


class ChatError(Exception):
    """Raised when a chat request to Claude fails. The message is
    scrubbed of the Alpha Vantage key, which MCP_URL embeds and
    which SDK errors can therefore echo back.
    """


def isAvailable() -> bool:
    return bool(os.environ.get('ANTHROPIC_API_KEY'))


def _requestParams(messages: list[dict[str, str]]) -> dict:
    return {
        'model': MODEL,
        'max_tokens': MAX_TOKENS,
        'betas': [MCP_BETA],
        'system': SYSTEM_PROMPT,
        'output_config': {'effort': 'medium'},
        'mcp_servers': [
            {'type': 'url', 'name': 'alphavantage', 'url': MCP_URL}
        ],
        'tools': [
            {'type': 'mcp_toolset', 'mcp_server_name': 'alphavantage'}
        ],
        'messages': messages,
    }


def _extractText(content: list) -> str:
    text = '\n'.join(
        block.text for block in content if block.type == 'text'
    )
    return text or '(no text response)'


def sendMessage(
    history: list[dict[str, str]], userText: str
) -> tuple[str, list[dict[str, str]]]:
    """Send userText plus prior history to Claude and return the
    assistant's reply text along with the updated history.
    """
    messages = history + [{'role': 'user', 'content': userText}]
    client = anthropic.Anthropic()
    try:
        response = client.beta.messages.create(**_requestParams(messages))
    except anthropic.AuthenticationError as e:
        message = f'Authentication failed: {e}'
    except anthropic.RateLimitError as e:
        message = f'Rate limited, try again shortly: {e}'
    except anthropic.APIConnectionError as e:
        message = f'Network error: {e}'
    except anthropic.APIStatusError as e:
        message = f'API error ({e.status_code}): {e.message}'
    except Exception as e:
        message = f'Unexpected error: {e}'
    else:
        replyText = _extractText(response.content)
        messages.append({'role': 'assistant', 'content': replyText})
        return replyText, messages
    # Raised out here, not inside the except blocks, so the original
    # exception is never attached as __context__ - it can hold the
    # key via MCP_URL. Keep this dedented if you refactor.
    raise ChatError(redactKey(message, ALPHAVANTAGE_API_KEY))
