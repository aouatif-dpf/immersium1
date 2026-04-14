"""
tts_service.py
--------------
Module de génération audio TTS pour ImmerSlide.
Fournisseur : OpenAI (tts-1 / tts-1-hd)

Scénarios couverts :
  - US-01 : Narration automatique d'un slide (lecture simple)
  - US-02 : Choix de la voix de narration
  - US-03 : Reformulation orale par GPT-4 (mode explication pédagogique)
  - US-04 : Mode cours complet — narration enchaînée de tous les slides
"""

import os
import re
from pathlib import Path
from openai import OpenAI

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Dossier de sortie pour les fichiers audio générés
AUDIO_DIR = Path("static/audio/tts")
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

# Voix disponibles OpenAI TTS
VOIX_DISPONIBLES = ["alloy", "echo", "fable", "onyx", "nova", "shimmer"]
VOIX_PAR_DEFAUT = "nova"  # Féminine, chaleureuse — bonne pour pédagogie


def _nettoyer_nom_fichier(nom: str) -> str:
    """Retire les caractères spéciaux d'un nom de fichier."""
    return re.sub(r"[^\w\-]", "_", nom)


# ──────────────────────────────────────────────
# US-01 + US-02 : Narration simple d'un slide
# ──────────────────────────────────────────────

def generer_narration_simple(
    texte: str,
    slide_id: str,
    voix: str = VOIX_PAR_DEFAUT,
    qualite: str = "standard"  # "standard" → tts-1, "hd" → tts-1-hd
) -> dict:
    """
    Convertit le texte d'un slide en fichier audio .mp3.

    Args:
        texte      : Contenu textuel brut du slide (extrait par Apache POI)
        slide_id   : Identifiant unique du slide (ex: "slide_3")
        voix       : Une des 6 voix OpenAI (défaut: nova)
        qualite    : "standard" pour dev/prototype, "hd" pour livraison finale

    Returns:
        dict avec chemin du fichier audio et métadonnées

    Exemple d'appel :
        generer_narration_simple("La mitose est...", "slide_2", voix="onyx")
    """
    if voix not in VOIX_DISPONIBLES:
        raise ValueError(f"Voix invalide '{voix}'. Choisir parmi : {VOIX_DISPONIBLES}")

    modele = "tts-1-hd" if qualite == "hd" else "tts-1"
    nom_fichier = _nettoyer_nom_fichier(f"narration_{slide_id}_{voix}")
    chemin = AUDIO_DIR / f"{nom_fichier}.mp3"

    response = client.audio.speech.create(
        model=modele,
        voice=voix,
        input=texte
    )
    response.stream_to_file(str(chemin))

    return {
        "type": "narration_simple",
        "slide_id": slide_id,
        "voix": voix,
        "modele": modele,
        "fichier": str(chemin),
        "url": f"/static/audio/tts/{chemin.name}"
    }


# ──────────────────────────────────────────────
# US-03 : Reformulation orale par GPT-4
#         (mode "prof malade" / explication pédagogique)
# ──────────────────────────────────────────────

def reformuler_en_oral(
    texte_slide: str,
    matiere: str = "général",
    niveau: str = "ingénierie"
) -> str:
    """
    Demande à GPT-4 de reformuler le contenu d'un slide
    comme un professeur qui l'explique à voix haute.

    La différence clé avec la narration simple :
    - La narration simple LIT le texte tel quel.
    - Cette fonction EXPLIQUE le texte — avec des transitions,
      des analogies, des emphases pédagogiques.

    Args:
        texte_slide : Contenu brut du slide
        matiere     : Sujet du cours (ex: "chimie organique")
        niveau      : Niveau des étudiants (ex: "ingénierie", "licence")

    Returns:
        Texte oral reformulé, prêt à être passé à tts-1-hd
    """
    prompt_systeme = f"""Tu es un professeur expert en {matiere} qui présente un cours oral 
à des étudiants en {niveau}. 

Reformule le contenu du slide comme si tu l'expliquais à voix haute en cours.
Consignes :
- Utilise un langage naturel et vivant, pas académique et sec
- Ajoute des transitions fluides ("Maintenant, regardons...", "Ce qu'il faut retenir ici, c'est que...")
- Reformule les définitions avec des exemples concrets si possible
- Durée cible : 30 à 60 secondes de parole (environ 80-150 mots)
- Ne lis PAS le texte mot à mot — explique-le
- N'utilise pas de formules comme "je vais vous expliquer" — commence directement"""

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": prompt_systeme},
            {"role": "user", "content": f"Contenu du slide à expliquer :\n\n{texte_slide}"}
        ],
        temperature=0.7
    )
    return response.choices[0].message.content


def generer_narration_pedagogique(
    texte_slide: str,
    slide_id: str,
    matiere: str = "général",
    niveau: str = "ingénierie",
    voix: str = VOIX_PAR_DEFAUT
) -> dict:
    """
    Pipeline complet US-03 :
    texte brut → GPT-4 reformulation → tts-1-hd → fichier audio

    Args:
        texte_slide : Contenu brut du slide
        slide_id    : Identifiant du slide
        matiere     : Sujet du cours
        niveau      : Niveau des étudiants
        voix        : Voix TTS à utiliser

    Returns:
        dict avec chemin audio + texte oral généré
    """
    # Étape 1 : reformulation pédagogique par GPT-4
    texte_oral = reformuler_en_oral(texte_slide, matiere, niveau)

    # Étape 2 : conversion en audio haute qualité
    nom_fichier = _nettoyer_nom_fichier(f"explication_{slide_id}_{voix}")
    chemin = AUDIO_DIR / f"{nom_fichier}.mp3"

    response = client.audio.speech.create(
        model="tts-1-hd",  # Toujours HD pour le mode pédagogique
        voice=voix,
        input=texte_oral
    )
    response.stream_to_file(str(chemin))

    return {
        "type": "narration_pedagogique",
        "slide_id": slide_id,
        "voix": voix,
        "modele": "tts-1-hd",
        "texte_oral": texte_oral,
        "fichier": str(chemin),
        "url": f"/static/audio/tts/{chemin.name}"
    }


# ──────────────────────────────────────────────
# US-04 : Mode cours complet — tous les slides enchaînés
# ──────────────────────────────────────────────

def generer_cours_complet(
    slides: list[dict],
    matiere: str = "général",
    niveau: str = "ingénierie",
    voix: str = VOIX_PAR_DEFAUT
) -> list[dict]:
    """
    Génère la narration pédagogique de tous les slides d'un cours.
    Chaque slide reçoit une explication orale naturelle avec transitions.

    Args:
        slides  : Liste de dicts [{"id": "slide_1", "texte": "..."}, ...]
        matiere : Sujet du cours
        niveau  : Niveau des étudiants
        voix    : Voix TTS utilisée pour tous les slides

    Returns:
        Liste de résultats audio, un par slide

    Note : Pour un cours de 10 slides, cela génère 10 appels GPT-4 + 10 appels TTS.
    Pour optimiser, on pourrait générer le script complet en un seul appel GPT-4
    puis découper — voir version optimisée ci-dessous.
    """
    resultats = []
    for i, slide in enumerate(slides):
        # Ajouter contexte de position pour des transitions naturelles
        contexte = ""
        if i == 0:
            contexte = "C'est le premier slide du cours."
        elif i == len(slides) - 1:
            contexte = "C'est le dernier slide du cours. Conclure naturellement."
        else:
            contexte = f"Slide {i+1} sur {len(slides)}. Faire la transition depuis le slide précédent."

        texte_complet = f"{contexte}\n\n{slide['texte']}"

        resultat = generer_narration_pedagogique(
            texte_slide=texte_complet,
            slide_id=slide["id"],
            matiere=matiere,
            niveau=niveau,
            voix=voix
        )
        resultats.append(resultat)

    return resultats


def get_voix_disponibles() -> list[dict]:
    """
    Retourne la liste des voix disponibles avec leur description.
    Utilisé par l'endpoint GET /audio/voix pour le sélecteur dans l'UI.
    """
    return [
        {"id": "alloy",   "description": "Neutre, équilibré·e",     "genre": "neutre"},
        {"id": "echo",    "description": "Clair, précis",            "genre": "masculin"},
        {"id": "fable",   "description": "Expressif, narratif",      "genre": "neutre"},
        {"id": "onyx",    "description": "Grave, posé, autoritaire", "genre": "masculin"},
        {"id": "nova",    "description": "Chaleureux, pédagogique",  "genre": "féminin"},
        {"id": "shimmer", "description": "Doux, clair",              "genre": "féminin"},
    ]