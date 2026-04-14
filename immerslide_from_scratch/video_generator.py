import os, uuid, sys, time, httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from shared.llm_client import async_client


VIDEO_DIR = "static/videos"
os.makedirs(VIDEO_DIR, exist_ok=True)


async def generate_video_content(request):

    full_prompt = f"{request.prompt}. Style: {request.style}."

    # 1) Create video job
    video = await async_client.videos.create(
        model="sora-2",
        prompt=full_prompt,
        size="1280x720",
        seconds="8"
    )

    video_id = video.id

    # 2) Poll until completion
    while True:
        video = await async_client.videos.retrieve(video_id)

        if video.status == "completed":
            break

        if video.status == "failed":
            return {"status": "failed", "message": "Video generation failed"}

        time.sleep(3)

    # 3) Download video
    content = await async_client.videos.download_content(
        video_id,
        variant="video"
    )

    video_uid = str(uuid.uuid4())[:8]
    filename = f"vid_{video_uid}.mp4"
    filepath = os.path.join(VIDEO_DIR, filename)

    # async download save (comme ton image version)
    async with httpx.AsyncClient() as c:
        # content.read() → bytes vidéo
        video_bytes = content.read()
        with open(filepath, "wb") as f:
            f.write(video_bytes)

    # 4) return URL
    base = os.environ.get("BASE_URL", "http://localhost:8000")

    return {
        "video_url": f"{base}/static/videos/{filename}",
        "filename": filename,
        "video_id": video_id
    }
