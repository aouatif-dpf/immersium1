import os, uuid, httpx, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from shared.llm_client import async_client

async def generate_image_content(request):
    full_prompt = f"{request.prompt}. Style: {request.style}."
    r = await async_client.images.generate(
        model="dall-e-3", prompt=full_prompt,
        size="1792x1024", quality="hd", n=1,
    )
    url = r.data[0].url
    img_id = str(uuid.uuid4())[:8]
    filename = f"img_{img_id}.png"
    filepath = f"static/images/{filename}"
    async with httpx.AsyncClient() as c:
        resp = await c.get(url)
        with open(filepath, "wb") as f:
            f.write(resp.content)
    base = os.environ.get("BASE_URL","http://localhost:8000")
    return {"image_url": f"{base}/static/images/{filename}", "filename": filename}
