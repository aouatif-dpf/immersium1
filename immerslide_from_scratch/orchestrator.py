import json, asyncio, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from shared.llm_client import async_client, GPT_MODEL
from shared.validator import validate_and_fix

async def run_full_pipeline(request):
    script = await _generate_script(request)
    media_map = {}
    if request.avec_images:
        media_map = await _generate_all_images(script, request)
    if request.avec_audio:
        media_map["audio"] = await _generate_narration(script, request)
    result = _assemble(script, media_map)
    validate_and_fix(result)
    return {"immerslide_json": result, "medias": media_map}

async def _generate_script(request):
    mots = ", ".join(request.mots_cles) if request.mots_cles else "Aucun"

    json_schema = '{"course_title":"...","immerslides":[{"id":1,"order":1,"title":"...","theme":"...","axis":"...","dalle_prompt":"...","narration":"...","screens":{"left":{"backgroundColor":"#hex","elements":[{"id":10,"type":"text","order":1,"content":"...","positionX":0.08,"positionY":0.10,"width":0.84,"height":0.25,"font_size":28,"font_color":"#hex","bold":true}]},"center":{"backgroundColor":"#hex","elements":[]},"right":{"backgroundColor":"#hex","elements":[]}}}]}'

    prompt = (
        f"Tu generes un cours immersif 3 ecrans (LEFT, CENTER, RIGHT).\n\n"
        f"Cours: {request.titre} | Domaine: {request.domaine or 'Ingenierie'} | Niveau: {request.niveau} | Langue: {request.langue} | Slides: {request.nb_slides} | Mots-cles: {mots}\n\n"
        "REGLES STRICTES pour les elements :\n"
        "- type TOUJOURS \"text\" (jamais icon, diagram, shape, image)\n"
        "- Champs OBLIGATOIRES : id, type, order, content, positionX, positionY, width, height, font_size, font_color, bold\n"
        "- positionX/positionY : float entre 0.0 et 0.9\n"
        "- width : float entre 0.3 et 0.95\n"
        "- height : float entre 0.1 et 0.9\n"
        "- font_size : entier entre 12 et 48\n"
        "- font_color : hex CONTRASTE au backgroundColor (fond clair -> couleur foncee, fond sombre -> couleur claire)\n"
        "- bold : true ou false\n"
        "- content : texte reel du cours, PAS de placeholder\n\n"
        "LEFT (512x288) : titre de la notion + concept cle court (2-3 elements max)\n"
        "CENTER (1024x576) : contenu principal detaille, formules, definitions (3-5 elements)\n"
        "RIGHT (512x288) : exemples, applications, complements (2-3 elements)\n\n"
        f"Retourne ce JSON (respecte exactement cette structure) :\n{json_schema}"
    )

    r = await async_client.chat.completions.create(
        model=GPT_MODEL, messages=[{"role":"user","content":prompt}],
        temperature=0.7, max_tokens=8000, response_format={"type":"json_object"},
    )
    return json.loads(r.choices[0].message.content)

async def _generate_all_images(script, request):
    from .image_generator import generate_image_content
    from .models import ImageGenerationRequest
    tasks, ids = [], []
    for s in script.get("immerslides",[]):
        tasks.append(generate_image_content(ImageGenerationRequest(
            prompt=s.get("dalle_prompt","illustration for "+s.get("title","")),
            screen_target="center", crop=False,
        )))
        ids.append(s.get("id"))
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return {i: (r.get("image_url") if not isinstance(r,Exception) else None) for i,r in zip(ids,results)}

async def _generate_narration(script, request):
    from .audio_generator import generate_audio_content
    from .models import AudioGenerationRequest
    text = " ".join(s.get("narration","") for s in script.get("immerslides",[]))
    if not text.strip(): return None
    return await generate_audio_content(AudioGenerationRequest(texte=text, langue=request.langue))

def _assemble(script, media_map):
    slides = []
    for s in script.get("immerslides",[]):
        sid = s.get("id")
        url = media_map.get(sid)
        if url:
            center = s.setdefault("screens",{}).setdefault("center",{})
            center.setdefault("elements",[]).insert(0,{
                "id": sid*100, "type":"image", "order":1,
                "image_filename": url,
                "positionX":0, "positionY":0, "width":1, "height":1
            })
        slides.append({k:v for k,v in s.items() if k not in ("dalle_prompt","narration")})
    audio = media_map.get("audio") or {}
    return {
        "schemaVersion": "immersive-slides.v3-generated",
        "course_title": script.get("course_title",""),
        "audio_narration_local": audio.get("audio_url","") if isinstance(audio,dict) else "",
        "immerslides": slides
    }