"""
sfx_service.py
--------------
Module de génération d'effets sonores (SFX) pour ImmerSlide.
Fournisseur principal : ElevenLabs Sound Effects API
Alternative open source : AudioCraft / AudioGen (Meta) — voir commentaires

Scénarios couverts :
  - US-05 : Son d'ambiance contextuel sur un slide (explosion chimique, etc.)
  - US-06 : Son de transition entre slides
  - US-08 : Alerte de réveil (wake-up sound)

Pourquoi ElevenLabs et pas OpenAI ?
  OpenAI n'a pas entraîné ses modèles sur des sons physiques/environnementaux.
  Ses modèles audio sont spécialisés sur la parole humaine (TTS/STT).
  ElevenLabs a un modèle SFX distinct, entraîné sur des banques de sons réels.
"""

import os
import re
import requests
from pathlib import Path

# Dossier de sortie pour les SFX générés
SFX_DIR = Path("static/audio/sfx")
SFX_DIR.mkdir(parents=True, exist_ok=True)

ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
ELEVENLABS_SFX_URL = "https://api.elevenlabs.io/v1/sound-generation"


def _nettoyer_nom_fichier(nom: str) -> str:
    return re.sub(r"[^\w\-]", "_", nom)


# ──────────────────────────────────────────────
# US-05 : Son d'ambiance contextuel
# ──────────────────────────────────────────────

def generer_sfx(
    prompt: str,
    nom_fichier: str,
    duree_secondes: float = 3.0,
    prompt_influence: float = 0.3
) -> dict:
    """
    Génère un effet sonore depuis un prompt texte en langage naturel.

    Args:
        prompt            : Description du son souhaité en anglais
                            Exemples :
                            "chemical explosion in a laboratory, sharp and short"
                            "medieval battlefield with swords and horses"
                            "human heartbeat, steady rhythm, medical"
                            "ocean waves on a rocky beach, calm"
        nom_fichier       : Nom de base du fichier .mp3 généré
        duree_secondes    : Durée cible du son (1.0 à 22.0 secondes)
        prompt_influence  : Influence du prompt sur le résultat (0.0 à 1.0)
                            Valeur basse = plus de créativité
                            Valeur haute = plus fidèle au prompt

    Returns:
        dict avec chemin du fichier, URL et métadonnées

    Exemple :
        generer_sfx("crowd cheering in a stadium", "foule_stade", duree_secondes=4.0)
    """
    if not ELEVENLABS_API_KEY:
        raise EnvironmentError(
            "Variable ELEVENLABS_API_KEY manquante. "
            "Créer un compte gratuit sur elevenlabs.io (10 000 crédits/mois offerts)."
        )

    headers = {
        "xi-api-key": ELEVENLABS_API_KEY,
        "Content-Type": "application/json"
    }
    payload = {
        "text": prompt,
        "duration_seconds": duree_secondes,
        "prompt_influence": prompt_influence
    }

    response = requests.post(ELEVENLABS_SFX_URL, json=payload, headers=headers)
    response.raise_for_status()

    nom_propre = _nettoyer_nom_fichier(nom_fichier)
    chemin = SFX_DIR / f"{nom_propre}.mp3"
    with open(chemin, "wb") as f:
        f.write(response.content)

    return {
        "type": "sfx",
        "prompt": prompt,
        "duree": duree_secondes,
        "fichier": str(chemin),
        "url": f"/static/audio/sfx/{chemin.name}"
    }


# ──────────────────────────────────────────────
# Bibliothèque de SFX pré-générés pour ImmerSlide
# Évite de rappeler l'API à chaque fois pour les mêmes sons
# ──────────────────────────────────────────────

BIBLIOTHEQUE_SFX = {
    # Sciences
    "explosion_chimique":   "chemical explosion in a laboratory, sharp and short, 2 seconds",
    "battement_coeur":      "human heartbeat, steady, medical, calm",
    "bulle_eau":            "bubbling water in a beaker, laboratory",
    "courant_electrique":   "electrical current buzzing, short zap",

    # Histoire / Sciences humaines
    "foule_medievale":      "medieval crowd cheering, swords clashing in the distance",
    "canon_bataille":       "distant cannon fire, battlefield, 18th century",
    "imprimerie":           "old printing press working, mechanical, rhythmic",
    "revolution_foule":     "large crowd chanting and shouting, revolution",

    # Géographie / Environnement
    "vague_ocean":          "ocean waves on a rocky beach, calm and steady",
    "foret_oiseaux":        "forest ambiance, birds singing, gentle wind",
    "seisme":               "earthquake rumbling, low frequency, brief",
    "vent_desert":          "desert wind, dry and warm",

    # Alertes / Interface
    "wake_up":              "gentle alarm bell, soft notification sound, attention",
    "validation":           "short positive chime, success sound, pleasant",
    "transition_page":      "soft page turn sound, gentle whoosh",
    "notification":         "soft notification ping, subtle",
}


def generer_sfx_bibliotheque(cle: str) -> dict:
    """
    Génère un SFX depuis la bibliothèque prédéfinie.
    Utilise le prompt associé à la clé.

    Args:
        cle : Clé de la bibliothèque (ex: "explosion_chimique")

    Returns:
        dict avec résultat audio

    Exemple :
        generer_sfx_bibliotheque("battement_coeur")
    """
    if cle not in BIBLIOTHEQUE_SFX:
        raise ValueError(
            f"Clé '{cle}' inconnue. "
            f"Clés disponibles : {list(BIBLIOTHEQUE_SFX.keys())}"
        )

    # Vérifier si le fichier existe déjà (cache local)
    chemin_cache = SFX_DIR / f"{cle}.mp3"
    if chemin_cache.exists():
        return {
            "type": "sfx_cache",
            "cle": cle,
            "fichier": str(chemin_cache),
            "url": f"/static/audio/sfx/{cle}.mp3",
            "depuis_cache": True
        }

    prompt = BIBLIOTHEQUE_SFX[cle]
    return generer_sfx(prompt=prompt, nom_fichier=cle)


def lister_sfx_disponibles() -> dict:
    """
    Retourne la bibliothèque SFX organisée par catégorie.
    Utilisé par GET /audio/sfx/bibliotheque
    """
    return {
        "sciences": [k for k in BIBLIOTHEQUE_SFX if k in [
            "explosion_chimique", "battement_coeur", "bulle_eau", "courant_electrique"
        ]],
        "histoire": [k for k in BIBLIOTHEQUE_SFX if k in [
            "foule_medievale", "canon_bataille", "imprimerie", "revolution_foule"
        ]],
        "geographie": [k for k in BIBLIOTHEQUE_SFX if k in [
            "vague_ocean", "foret_oiseaux", "seisme", "vent_desert"
        ]],
        "interface": [k for k in BIBLIOTHEQUE_SFX if k in [
            "wake_up", "validation", "transition_page", "notification"
        ]],
    }