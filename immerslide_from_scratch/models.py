from pydantic import BaseModel, Field
from typing import Optional, List

class TextGenerationRequest(BaseModel):
    titre: str = Field(..., min_length=3)
    axe_pedagogique: Optional[str] = None
    langue: str = 'fr'
    niveau: str = 'M1'
    contexte: Optional[str] = None

class ImageGenerationRequest(BaseModel):
    prompt: str = Field(..., min_length=10)
    style: str = 'educational diagram, dark background'
    screen_target: str = 'center'
    crop: bool = True

class AudioGenerationRequest(BaseModel):
    texte: str = Field(..., min_length=5)
    voix: str = 'alloy'
    langue: str = 'fr'


class VideoGenerationRequest(BaseModel):
    prompt: str = Field(..., min_length=10)
    style: str = Field(default="cinematic")

    # durée utilisée dans Sora
    duration_seconds: int = Field(default=8, ge=1, le=60)

class ElementGenerationRequest(BaseModel):
    type_element: str
    prompt: str
    screen: str = 'center'
    langue: str = 'fr'
    niveau: str = 'M1'
    contexte_slide: Optional[dict] = None

class FullPipelineRequest(BaseModel):
    titre: str = Field(..., min_length=5)
    langue: str = 'fr'
    nb_slides: int = Field(5, ge=1, le=10)
    niveau: str = 'M1'
    mots_cles: Optional[List[str]] = None
    domaine: Optional[str] = None
    avec_images: bool = True
    avec_video: bool = False
    avec_audio: bool = False

class GenerationResponse(BaseModel):
    success: bool
    message: str
    data: Optional[dict] = None

class FullPipelineResponse(BaseModel):
    success: bool
    message: str
    immerslide_json: Optional[dict] = None
    medias_generes: Optional[dict] = None
    duree_generation_secondes: Optional[float] = None
