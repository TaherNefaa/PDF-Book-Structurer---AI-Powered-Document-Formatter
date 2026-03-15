import fitz


def extract_pages_text(pdf_path):
    """Extraction texte simple"""
    doc = fitz.open(pdf_path)
    pages = []
    
    for page in doc:
        text = page.get_text()
        pages.append({
            "page_number": page.number + 1,
            "text": text
        })
    
    doc.close()
    return pages


# NOUVEAU: Extraction avec métadonnées visuelles
def extract_pages_with_style(pdf_path):
    """Extraction avec infos de style pour détecteur Fluo"""
    doc = fitz.open(pdf_path)
    pages = []
    
    for page in doc:
        blocks = page.get_text("dict")["blocks"]
        blocs_style = []
        
        for block in blocks:
            if "lines" in block:
                for line in block["lines"]:
                    for span in line["spans"]:
                        blocs_style.append({
                            "text": span["text"],
                            "font": span["font"],
                            "size": span["size"],
                            "flags": span["flags"],
                            "color": span["color"],
                            "bbox": span["bbox"],
                            "origin": span["origin"]
                        })
        
        pages.append({
            "page_number": page.number + 1,
            "blocks": blocs_style,
            "width": page.rect.width,
            "height": page.rect.height
        })
    
    doc.close()
    return pages