"""
audio_router.py
---------------
Router FastAPI pour le module audio immersif d'ImmerSlide.
À inclure dans main.py avec :

    from audio_content.audio_router import audio_router
    app.include_router(audio_router, prefix="/audio", tags=["Audio Immersif"])

Différence avec /generate/audio (ancien endpoint) :
    /generate/audio  → TTS basique générique, texte → mp3, usage interne pipeline
    /audio/*         → Endpoints métier spécialisés par objectif sonore

Organisation par Épic Scrum :
    ÉPIC 1 — Narration TTS (OpenAI)
        GET  /audio/voix
        POST /audio/narration/simple
        POST /audio/narration/pedagogique
        POST /audio/narration/cours-complet

    ÉPIC 2 — SFX & Ambiance (ElevenLabs)
        GET  /audio/sfx/bibliotheque
        POST /audio/sfx/generer
        POST /audio/sfx/bibliotheque/{cle}
        GET  /audio/sfx/transition/{style}

    ÉPIC 4 — Accessibilité (Phase 2)
        POST /audio/accessibilite/image

    Système
        GET  /audio/health
"""

import os
import shutil
import tempfile
from typing import Optional

from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel

from .tts_service import (
    generer_narration_simple,
    generer_narration_pedagogique,
    generer_cours_complet,
    get_voix_disponibles,
    VOIX_DISPONIBLES,
)
from .sfx_service import (
    generer_sfx,
    generer_sfx_bibliotheque,
    lister_sfx_disponibles,
)
from .accessibility_service import generer_audio_description_image

audio_router = APIRouter()


# ══════════════════════════════════════════════
# MODÈLES PYDANTIC
# ══════════════════════════════════════════════

class NarrationSimpleRequest(BaseModel):
    texte: str
    slide_id: str
    voix: Optional[str] = "nova"
    qualite: Optional[str] = "standard"   # "standard" → tts-1 | "hd" → tts-1-hd

    model_config = {
        "json_schema_extra": {
            "example": {
                "texte": "La mitose est le processus de division cellulaire...",
                "slide_id": "slide_3",
                "voix": "nova",
                "qualite": "hd"
            }
        }
    }


class NarrationPedagogiqueRequest(BaseModel):
    texte_slide: str
    slide_id: str
    matiere: Optional[str] = "général"
    niveau: Optional[str] = "ingénierie"
    voix: Optional[str] = "nova"

    model_config = {
        "json_schema_extra": {
            "example": {
                "texte_slide": "Réaction de combustion : CH4 + 2O2 → CO2 + 2H2O",
                "slide_id": "slide_5",
                "matiere": "chimie",
                "niveau": "ingénierie",
                "voix": "nova"
            }
        }
    }


class CoursCompletRequest(BaseModel):
    slides: list[dict]   # [{"id": "slide_1", "texte": "..."}, ...]
    matiere: Optional[str] = "général"
    niveau: Optional[str] = "ingénierie"
    voix: Optional[str] = "nova"

    model_config = {
        "json_schema_extra": {
            "example": {
                "slides": [
                    {"id": "slide_1", "texte": "Introduction au machine learning..."},
                    {"id": "slide_2", "texte": "Les types d'apprentissage supervisé..."}
                ],
                "matiere": "informatique",
                "niveau": "master",
                "voix": "onyx"
            }
        }
    }


class SFXLibreRequest(BaseModel):
    prompt: str
    nom_fichier: str
    duree_secondes: Optional[float] = 3.0
    prompt_influence: Optional[float] = 0.3

    model_config = {
        "json_schema_extra": {
            "example": {
                "prompt": "chemical explosion in a laboratory, sharp and short",
                "nom_fichier": "explosion_chimie_slide4",
                "duree_secondes": 2.5
            }
        }
    }


# ══════════════════════════════════════════════
# ÉPIC 1 — Narration TTS (OpenAI)
# ══════════════════════════════════════════════

@audio_router.get(
    "/voix",
    summary="US-02 · Liste des voix TTS disponibles",
    description=(
        "Retourne les 6 voix OpenAI avec leur description et genre. "
        "Utilisé par l'interface de sélection côté professeur."
    )
)
def lister_voix():
    return {
        "voix": get_voix_disponibles(),
        "voix_par_defaut": "nova",
        "modeles": {
            "standard": "tts-1 — rapide, bon pour prototype et dev",
            "hd": "tts-1-hd — haute qualité, pour version finale livrée"
        }
    }


@audio_router.post(
    "/narration/simple",
    summary="US-01 · Narration simple — lecture du texte d'un slide",
    description=(
        "Lit le texte du slide tel quel via OpenAI TTS. "
        "Rapide et direct. Pour une explication reformulée, "
        "utiliser POST /audio/narration/pedagogique."
    )
)
async def creer_narration_simple(payload: NarrationSimpleRequest):
    if payload.voix not in VOIX_DISPONIBLES:
        raise HTTPException(
            status_code=400,
            detail=f"Voix '{payload.voix}' invalide. Disponibles : {VOIX_DISPONIBLES}"
        )
    if not payload.texte.strip():
        raise HTTPException(status_code=400, detail="Le texte ne peut pas être vide.")
    try:
        resultat = generer_narration_simple(
            texte=payload.texte,
            slide_id=payload.slide_id,
            voix=payload.voix,
            qualite=payload.qualite
        )
        return {"success": True, "data": resultat}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@audio_router.post(
    "/narration/pedagogique",
    summary="US-03 · Explication orale par IA (mode prof / prof malade)",
    description=(
        "Pipeline en 2 étapes :\n"
        "1. GPT-4 reformule le contenu en explication orale naturelle\n"
        "2. tts-1-hd lit cette explication à voix haute\n\n"
        "Différence clé : ne lit pas le texte mot à mot, l'explique "
        "avec transitions et emphases pédagogiques."
    )
)
async def creer_narration_pedagogique(payload: NarrationPedagogiqueRequest):
    if not payload.texte_slide.strip():
        raise HTTPException(status_code=400, detail="Le texte du slide ne peut pas être vide.")
    try:
        resultat = generer_narration_pedagogique(
            texte_slide=payload.texte_slide,
            slide_id=payload.slide_id,
            matiere=payload.matiere,
            niveau=payload.niveau,
            voix=payload.voix
        )
        return {"success": True, "data": resultat}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@audio_router.post(
    "/narration/cours-complet",
    summary="US-04 · Mode cours complet — révision autonome de tous les slides",
    description=(
        "Génère la narration pédagogique de tous les slides en séquence.\n"
        "Chaque slide reçoit une explication orale avec transitions naturelles.\n\n"
        "⚠️ Génère N appels GPT-4 + N appels TTS. "
        "Pour 10 slides, compter 2-5 minutes de traitement."
    )
)
async def creer_cours_complet(payload: CoursCompletRequest):
    if not payload.slides:
        raise HTTPException(status_code=400, detail="La liste de slides ne peut pas être vide.")
    try:
        resultats = generer_cours_complet(
            slides=payload.slides,
            matiere=payload.matiere,
            niveau=payload.niveau,
            voix=payload.voix
        )
        return {
            "success": True,
            "nb_slides": len(resultats),
            "data": resultats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ══════════════════════════════════════════════
# ÉPIC 2 — SFX & Ambiance (ElevenLabs)
# ══════════════════════════════════════════════

@audio_router.get(
    "/sfx/bibliotheque",
    summary="Catalogue SFX disponibles par catégorie",
    description=(
        "Liste les sons d'ambiance prédéfinis organisés par catégorie : "
        "sciences, histoire, géographie, interface. "
        "Utiliser POST /audio/sfx/bibliotheque/{cle} pour générer l'un d'eux."
    )
)
def voir_bibliotheque_sfx():
    return lister_sfx_disponibles()


@audio_router.post(
    "/sfx/generer",
    summary="US-05 · Générer un SFX depuis un prompt libre (ElevenLabs)",
    description=(
        "Génère un effet sonore depuis n'importe quel prompt en anglais.\n\n"
        "Exemples de prompts :\n"
        "- 'chemical explosion in a laboratory, sharp and short'\n"
        "- 'medieval battlefield, swords clashing'\n"
        "- 'ocean waves on a rocky beach, calm'\n\n"
        "Requiert la variable ELEVENLABS_API_KEY (plan Free = 10k crédits/mois)."
    )
)
async def creer_sfx_libre(payload: SFXLibreRequest):
    if not payload.prompt.strip():
        raise HTTPException(status_code=400, detail="Le prompt ne peut pas être vide.")
    try:
        resultat = generer_sfx(
            prompt=payload.prompt,
            nom_fichier=payload.nom_fichier,
            duree_secondes=payload.duree_secondes,
            prompt_influence=payload.prompt_influence
        )
        return {"success": True, "data": resultat}
    except EnvironmentError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@audio_router.post(
    "/sfx/bibliotheque/{cle}",
    summary="US-05 · Générer un SFX depuis le catalogue prédéfini",
    description=(
        "Génère un SFX depuis la bibliothèque interne avec un prompt optimisé.\n"
        "Si le fichier existe déjà en cache local, retourne le fichier existant "
        "(aucun appel API consommé).\n\n"
        "Clés disponibles : voir GET /audio/sfx/bibliotheque"
    )
)
async def creer_sfx_catalogue(cle: str):
    try:
        resultat = generer_sfx_bibliotheque(cle)
        return {"success": True, "data": resultat}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except EnvironmentError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@audio_router.get(
    "/sfx/transition/{style}",
    summary="US-06 · URL du son de transition entre slides",
    description=(
        "Retourne l'URL d'un son de transition prégénéré (asset statique).\n\n"
        "Styles : page | whoosh | click | notification\n\n"
        "Ces fichiers sont générés une seule fois via POST /audio/sfx/bibliotheque/transition_page "
        "puis servis statiquement — aucun appel API en production."
    )
)
def get_son_transition(style: str):
    styles_valides = ["page", "whoosh", "click", "notification"]
    if style not in styles_valides:
        raise HTTPException(
            status_code=400,
            detail=f"Style invalide. Choisir parmi : {styles_valides}"
        )
    return {
        "style": style,
        "url": f"/static/audio/sfx/transition_{style}.mp3",
        "conseil": "Générer une fois via POST /audio/sfx/bibliotheque/transition_page puis réutiliser."
    }


# ══════════════════════════════════════════════
# ÉPIC 4 — Accessibilité (Phase 2 — post-PFE)
# ══════════════════════════════════════════════

@audio_router.post(
    "/accessibilite/image",
    summary="US-11 · Description audio d'une image pour malvoyants (Phase 2)",
    description=(
        "Pipeline accessibilité :\n"
        "Image uploadée → GPT-4 Vision (description pédagogique) → tts-1 → .mp3\n\n"
        "Permet aux étudiants malvoyants d'entendre une description de chaque image.\n"
        "Conformité WCAG 2.1 niveau AA.\n\n"
        "⚠️ Fonctionnalité Phase 2 — post-livraison PFE."
    )
)
async def decrire_image_audio(
    image: UploadFile = File(...),
    slide_id: str = "slide_0",
    contexte: str = "",
    matiere: str = "général",
    voix: str = "nova"
):
    suffix = ("." + image.filename.split(".")[-1]) if image.filename and "." in image.filename else ".png"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        shutil.copyfileobj(image.file, tmp)
        chemin_tmp = tmp.name
    try:
        resultat = generer_audio_description_image(
            chemin_image=chemin_tmp,
            image_id=slide_id,
            contexte_slide=contexte,
            matiere=matiere,
            voix=voix
        )
        return {"success": True, "data": resultat}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        os.unlink(chemin_tmp)


# ══════════════════════════════════════════════
# SYSTÈME — Health check
# ══════════════════════════════════════════════

@audio_router.get(
    "/health",
    summary="Statut du module audio — variables d'environnement et services"
)
def audio_health():
    openai_ok = bool(os.getenv("OPENAI_API_KEY"))
    elevenlabs_ok = bool(os.getenv("ELEVENLABS_API_KEY"))
    return {
        "status": "ok" if openai_ok else "degraded",
        "services": {
            "openai_tts": "✅ disponible" if openai_ok else "❌ OPENAI_API_KEY manquante",
            "elevenlabs_sfx": "✅ disponible" if elevenlabs_ok else "⚠️ ELEVENLABS_API_KEY manquante — SFX désactivé",
        },
        "endpoints_actifs": {
            "narration_simple":       openai_ok,
            "narration_pedagogique":  openai_ok,
            "cours_complet":          openai_ok,
            "sfx_libre":              elevenlabs_ok,
            "sfx_catalogue":          elevenlabs_ok,
            "accessibilite_image":    openai_ok,
        }
    }