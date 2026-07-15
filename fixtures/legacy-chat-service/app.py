import os

OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-3.5-turbo')
OPENAI_BASE_URL = os.getenv('OPENAI_BASE_URL', 'https://api.openai.com/v1')
SYSTEM_PROMPT = 'You are a support copilot. Keep answers short and useful.'


def build_payload(user_message: str):
    return {
        'model': OPENAI_MODEL,
        'base_url': OPENAI_BASE_URL,
        'messages': [
            {'role': 'system', 'content': SYSTEM_PROMPT},
            {'role': 'user', 'content': user_message},
        ],
    }
