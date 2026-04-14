"""
main.py — ImmerSlide API
-------------------------
Version intégrant le module audio immersif.

Changements par rapport à la version précédente :
  + Import du audio_router depuis audio_content/
  + Inclusion du router avec prefix="/audio"
  + Suppression du double app.add_middleware CORSMiddleware (bug corrigé)
  + Suppression du double app.mount("/static", ...) (bug corrigé)

Endpoints existants (inchangés) :
  /generate/*  → pipeline PPT → ImmerSlide (scratch_router)

Nouveaux endpoints audio :
  /audio/voix                       → liste des 6 voix TTS
  /audio/narration/simple           → US-01 lecture simple
  /audio/narration/pedagogique      → US-03 explication orale GPT-4
  /audio/narration/cours-complet    → US-04 cours entier enchaîné
  /audio/sfx/bibliotheque           → catalogue SFX
  /audio/sfx/generer                → US-05 SFX depuis prompt libre
  /audio/sfx/bibliotheque/{cle}     → US-05 SFX depuis catalogue
  /audio/sfx/transition/{style}     → US-06 son de transition
  /audio/accessibilite/image        → US-11 description image (Phase 2)
  /audio/health                     → statut du module audio
"""

import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from dotenv import load_dotenv

load_dotenv()

# ── Routers ─────────────────────────────────────────────────
from immerslide_from_scratch.router import router as scratch_router
from audio_content.audio_router import audio_router

# ── App ─────────────────────────────────────────────────────
app = FastAPI(
    title="Immersium API",
    version="2.0.0",
    docs_url="/docs",
    description=(
        "Pipeline de conversion PPT → ImmerSlide avec module audio immersif. "
        "Voir /docs pour tous les endpoints disponibles."
    )
)

# ── CORS (une seule fois) ────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:4200",
        "http://127.0.0.1:4200",
        "*"          # Pour le dev — restreindre en production
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Dossiers statiques (créés si absents) ───────────────────
for dossier in [
    "static/images",
    "static/videos",
    "static/audio",
    "static/audio/tts",
    "static/audio/sfx",
    "static/audio/accessibility",
    "static/generated",
]:
    os.makedirs(dossier, exist_ok=True)

# ── Montage static (une seule fois) ─────────────────────────
app.mount("/static", StaticFiles(directory="static"), name="static")

# ── Routers ─────────────────────────────────────────────────
app.include_router(scratch_router, prefix="/generate", tags=["🎨 Génération PPT → ImmerSlide"])
app.include_router(audio_router,   prefix="/audio",    tags=["🔊 Audio Immersif"])

# ── Routes utilitaires ───────────────────────────────────────
@app.get("/viewer")
def viewer():
    return FileResponse("static/immerslide_viewer.html")

@app.get("/")
async def root():
    return {
        "message": "Immersium API",
        "status": "running",
        "version": "2.0.0",
        "docs": "http://localhost:8000/docs",
        "modules": {
            "generation": "/generate — pipeline PPT → ImmerSlide",
            "audio":      "/audio    — module audio immersif"
        }
    }

@app.get("/health")
async def health():
    key = os.environ.get("OPENAI_API_KEY", "")
    elabs = os.environ.get("ELEVENLABS_API_KEY", "")
    return {
        "status": "ok",
        "openai_configured":      bool(key),
        "elevenlabs_configured":  bool(elabs),
        "key_preview":            key[:8] + "..." if key else "NOT SET"
    }

# ── Lancement direct ─────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)