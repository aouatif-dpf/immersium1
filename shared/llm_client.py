import os
from openai import OpenAI, AsyncOpenAI

client = OpenAI(api_key=os.environ.get('OPENAI_API_KEY'))
async_client = AsyncOpenAI(api_key=os.environ.get('OPENAI_API_KEY'))

GPT_MODEL   = os.environ.get('GPT_MODEL',   'gpt-4.1')
IMAGE_MODEL = os.environ.get('IMAGE_MODEL', 'dall-e-3')
TTS_MODEL   = os.environ.get('TTS_MODEL',   'gpt-4o-mini-tts')
TTS_VOICE   = os.environ.get('TTS_VOICE',   'alloy')
