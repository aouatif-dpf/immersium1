import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from shared.llm_client import async_client, GPT_MODEL
from shared.validator import validate_and_fix

async def generate_text_content(request):
    prompt = f'''Genere UN ImmerSlide complet (3 ecrans) sur : {request.titre}
Axe : {request.axe_pedagogique or 'General'} | Langue : {request.langue} | Niveau : {request.niveau}

CONTRAINTES :
- positionX + width <= 1.0, positionY + height <= 1.0
- font_color toujours clair (#ffffff, #e0e8ff...)
- font_size CENTER titres 30-50, corps 14-22
- font_size LEFT/RIGHT titres 20-30, corps 12-18
- backgroundColor sombre (#0a0f1e, #140c04...)
- IDs uniques

Retourne UNIQUEMENT ce JSON :
{{"id":1,"order":1,"title":"{request.titre}","theme":"theme","axis":"{request.axe_pedagogique or ''}","screens":{{"left":{{"backgroundColor":"#0a1020","elements":[]}},"center":{{"backgroundColor":"#060d18","elements":[]}},"right":{{"backgroundColor":"#0a1020","elements":[]}}}}}}'''

    r = await async_client.chat.completions.create(
        model=GPT_MODEL,
        messages=[{"role":"user","content":prompt}],
        temperature=0.7, max_tokens=3000,
        response_format={"type":"json_object"},
    )
    slide = json.loads(r.choices[0].message.content)
    validate_and_fix({"immerslides":[slide]})
    return {"slide": slide}

async def generate_single_element(request):
    prompt = f'Genere UN element texte JSON ImmerSlide. Instruction: {request.prompt}. Ecran: {request.screen}. Retourne UNIQUEMENT: {{"id":1,"type":"text","order":1,"content":"...","positionX":0.06,"positionY":0.10,"width":0.88,"height":0.80,"font_size":16,"bold":false,"font_color":"#e0e8ff","font_family":"Arial"}}'
    r = await async_client.chat.completions.create(
        model=GPT_MODEL,
        messages=[{"role":"user","content":prompt}],
        temperature=0.6, max_tokens=500,
        response_format={"type":"json_object"},
    )
    return json.loads(r.choices[0].message.content)
