"""
accessibility_service.py
------------------------
Module d'accessibilité audio pour ImmerSlide.
Fournisseur : OpenAI GPT-4 Vision + tts-1

Scénarios couverts :
  - US-11 : Description audio des images pour personnes malvoyantes
            (Phase 2 — post-livraison PFE)

Principe :
  1. Une image du slide est envoyée à GPT-4 Vision
  2. GPT-4 génère une description textuelle pédagogique
  3. Cette description est convertie en audio par tts-1
  4. L'étudiant malvoyant entend le cours sans voir les images

Conformité : WCAG 2.1 niveau AA (alternative textuelle pour les images)
"""

import os
import base64
import re
from pathlib import Path
from openai import OpenAI

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

AUDIO_DIR = Path("static/audio/accessibility")
AUDIO_DIR.mkdir(parents=True, exist_ok=True)


def _nettoyer_nom_fichier(nom: str) -> str:
    return re.sub(r"[^\w\-]", "_", nom)


def _encoder_image_base64(chemin_image: str) -> str:
    """Encode une image locale en base64 pour l'API OpenAI Vision."""
    with open(chemin_image, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def _detecter_type_image(chemin: str) -> str:
    """Retourne le MIME type selon l'extension."""
    ext = Path(chemin).suffix.lower()
    types = {".jpg": "image/jpeg", ".jpeg": "image/jpeg",
             ".png": "image/png", ".gif": "image/gif", ".webp": "image/webp"}
    return types.get(ext, "image/png")


# ──────────────────────────────────────────────
# US-11 : Description pédagogique d'une image
# ──────────────────────────────────────────────

def decrire_image(
    chemin_image: str,
    contexte_slide: str = "",
    matiere: str = "général"
) -> str:
    """
    Génère une description textuelle pédagogique d'une image de slide.

    Args:
        chemin_image   : Chemin local vers le fichier image
        contexte_slide : Texte du slide pour contextualiser la description
        matiere        : Sujet du cours pour adapter le vocabulaire

    Returns:
        Description textuelle en français, orientée pédagogie

    Exemple :
        decrire_image("static/images/mitose.png", "Le cycle cellulaire", "biologie")
    """
    image_b64 = _encoder_image_base64(chemin_image)
    media_type = _detecter_type_image(chemin_image)

    prompt_systeme = f"""Tu es un assistant pédagogique expert en {matiere}.
Tu décris des images de slides de cours pour des étudiants malvoyants.

Règles de description :
- Commence par identifier le type d'image : "Ce schéma montre...", "Ce graphique représente...", "Cette photographie illustre..."
- Décris les éléments principaux de gauche à droite, de haut en bas
- Mentionne les légendes, titres, flèches et numéros visibles
- Explique brièvement la signification pédagogique de l'image
- Longueur : 2 à 4 phrases maximum
- Langue : français, vocabulaire adapté au niveau ingénierie
- N'utilise pas "l'image montre" mais des formulations précises"""

    contexte_msg = f"Contexte du slide : {contexte_slide}\n\n" if contexte_slide else ""

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": prompt_systeme},
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": f"{contexte_msg}Décris cette image pour un étudiant malvoyant :"
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{media_type};base64,{image_b64}",
                            "detail": "high"
                        }
                    }
                ]
            }
        ],
        max_tokens=300
    )
    return response.choices[0].message.content


def generer_audio_description_image(
    chemin_image: str,
    image_id: str,
    contexte_slide: str = "",
    matiere: str = "général",
    voix: str = "nova"
) -> dict:
    """
    Pipeline complet US-11 :
    Image → GPT-4 Vision (description) → tts-1 → fichier audio

    Args:
        chemin_image   : Chemin local vers l'image
        image_id       : Identifiant unique de l'image (ex: "slide_3_img_1")
        contexte_slide : Texte du slide pour contextualiser
        matiere        : Sujet du cours
        voix           : Voix TTS

    Returns:
        dict avec description textuelle + chemin audio
    """
    # Étape 1 : description visuelle par GPT-4 Vision
    description = decrire_image(chemin_image, contexte_slide, matiere)

    # Étape 2 : conversion en audio
    nom_fichier = _nettoyer_nom_fichier(f"img_desc_{image_id}")
    chemin_audio = AUDIO_DIR / f"{nom_fichier}.mp3"

    response = client.audio.speech.create(
        model="tts-1",
        voice=voix,
        input=description
    )
    response.stream_to_file(str(chemin_audio))

    return {
        "type": "description_image",
        "image_id": image_id,
        "description_textuelle": description,
        "fichier": str(chemin_audio),
        "url": f"/static/audio/accessibility/{chemin_audio.name}"
    }