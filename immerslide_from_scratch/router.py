import time
from fastapi import APIRouter, HTTPException
from .models import TextGenerationRequest, ImageGenerationRequest, AudioGenerationRequest, VideoGenerationRequest, ElementGenerationRequest, FullPipelineRequest, GenerationResponse, FullPipelineResponse
from .text_generator import generate_text_content, generate_single_element
from .image_generator import generate_image_content
from .audio_generator import generate_audio_content
from .orchestrator import run_full_pipeline

router = APIRouter()

@router.post("/text", response_model=GenerationResponse)
async def generate_text(request: TextGenerationRequest):
    try:
        result = await generate_text_content(request)
        return GenerationResponse(success=True, message=f"Texte genere pour '{request.titre}'", data=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/image", response_model=GenerationResponse)
async def generate_image(request: ImageGenerationRequest):
    try:
        result = await generate_image_content(request)
        return GenerationResponse(success=True, message="Image generee", data=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/audio", response_model=GenerationResponse)
async def generate_audio(request: AudioGenerationRequest):
    try:
        result = await generate_audio_content(request)
        return GenerationResponse(success=True, message="Audio genere", data=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/video", response_model=GenerationResponse)
async def generate_video(request: VideoGenerationRequest):
    try:
        from .video_generator import generate_video_content
        result = await generate_video_content(request)
        return GenerationResponse(success=True, message="Video", data=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/element", response_model=GenerationResponse)
async def generate_element(request: ElementGenerationRequest):
    try:
        if request.type_element == "text":
            result = await generate_single_element(request)
        elif request.type_element == "image":
            result = await generate_image_content(ImageGenerationRequest(prompt=request.prompt, screen_target=request.screen, crop=False))
        elif request.type_element == "audio":
            result = await generate_audio_content(AudioGenerationRequest(texte=request.prompt, langue=request.langue))
        else:
            raise HTTPException(status_code=400, detail=f"Type '{request.type_element}' non supporte")
        return GenerationResponse(success=True, message=f"Element '{request.type_element}' genere", data=result)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/full", response_model=FullPipelineResponse)
async def generate_full(request: FullPipelineRequest):
    t = time.time()
    try:
        result = await run_full_pipeline(request)
        return FullPipelineResponse(success=True, message=f"Pipeline termine en {round(time.time()-t,2)}s", immerslide_json=result.get("immerslide_json"), medias_generes=result.get("medias"), duree_generation_secondes=round(time.time()-t,2))
    except Exception as e:
        import traceback
        traceback.print_exc() 
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/test-openai")
async def test_openai():
    try:
        from shared.llm_client import async_client, GPT_MODEL
        r = await async_client.chat.completions.create(model=GPT_MODEL, messages=[{"role":"user","content":"Dis OK en un mot."}], max_tokens=10)
        return {"success":True,"model":GPT_MODEL,"response":r.choices[0].message.content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
