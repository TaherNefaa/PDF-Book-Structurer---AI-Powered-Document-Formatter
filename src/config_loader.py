import json
from pydantic import BaseModel


class StyleConfig(BaseModel):
    document_type: str
    page_size: str
    font_family: str
    body_font_size: int
    line_spacing: float
    margin_top: str
    margin_bottom: str
    margin_left: str
    margin_right: str
    chapter_style: str
    include_toc: bool
    page_numbers: bool
    text_align: str

    use_ai_for_toc: bool
    toc_start_page: int | None = None
    toc_end_page: int | None = None
    toc_extra_pages_after_start: int = 2
    toc_candidate_pages: int = 4
    
    # NOUVEAU: Matching et découpage
    tolerance_page: int = 5          # Pages ± pour chercher titre
    seuil_similarite: float = 0.75     # Score min pour matcher titre
    max_pages_chunk: int = 50         # Limite taille chunk
    
    # NOUVEAU: Nettoyage
    nettoyer_headers: bool = True
    nettoyer_footers: bool = True
    nettoyer_numeros_page: bool = True
    
    # NOUVEAU: Export
    output_pdf: bool = True
    output_docx: bool = True
    output_latex_source: bool = False


def load_config(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return StyleConfig(**data)