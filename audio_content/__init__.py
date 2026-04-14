"""
audio_content/
--------------
Module audio pour ImmerSlide — Immersion sonore pédagogique

Fichiers :
  tts_service.py          → Narration TTS (OpenAI) — US-01, US-02, US-03, US-04
  sfx_service.py          → Effets sonores (ElevenLabs) — US-05, US-06, US-08
  accessibility_service.py → Description images malvoyants (OpenAI Vision) — US-11

Variables d'environnement requises :
  OPENAI_API_KEY      → Obligatoire (TTS + GPT-4 + Vision)
  ELEVENLABS_API_KEY  → Requis uniquement pour les SFX (plan Free suffisant pour PFE)
"""

from .tts_service import (
    generer_narration_simple,
    generer_narration_pedagogique,
    generer_cours_complet,
    get_voix_disponibles,
    VOIX_DISPONIBLES,
    VOIX_PAR_DEFAUT,
)

from .sfx_service import (
    generer_sfx,
    generer_sfx_bibliotheque,
    lister_sfx_disponibles,
    BIBLIOTHEQUE_SFX,
)

from .accessibility_service import (
    decrire_image,
    generer_audio_description_image,
)

__all__ = [
    # TTS
    "generer_narration_simple",
    "generer_narration_pedagogique",
    "generer_cours_complet",
    "get_voix_disponibles",
    "VOIX_DISPONIBLES",
    "VOIX_PAR_DEFAUT",
    # SFX
    "generer_sfx",
    "generer_sfx_bibliotheque",
    "lister_sfx_disponibles",
    "BIBLIOTHEQUE_SFX",
    # Accessibilité
    "decrire_image",
    "generer_audio_description_image",
]