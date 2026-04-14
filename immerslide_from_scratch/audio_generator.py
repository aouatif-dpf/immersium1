import os, uuid, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from shared.llm_client import async_client, TTS_MODEL, TTS_VOICE

async def generate_audio_content(request):
    audio_id = str(uuid.uuid4())[:8]
    filename = f"audio_{audio_id}.mp3"
    filepath = f"static/audio/{filename}"
    texte = request.texte if hasattr(request,'texte') else request.prompt
    voix  = request.voix  if hasattr(request,'voix')  else TTS_VOICE
    r = await async_client.audio.speech.create(
        model=TTS_MODEL, voice=voix, input=texte, response_format="mp3",
    )
    with open(filepath,"wb") as f:
        f.write(r.content)
    base = os.environ.get("BASE_URL","http://localhost:8000")
    return {"audio_url": f"{base}/static/audio/{filename}", "filename": filename}
