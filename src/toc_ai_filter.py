#toc_ai_filter.py
def build_toc_ai_prompt(candidate_pages):
    parts = []

    for page in candidate_pages:
        parts.append(f"Page {page['page_number']}")
        lines = page["text"].splitlines()

        for line in lines:
            stripped = line.strip()
            if stripped:
                parts.append(stripped)

        parts.append("")

    pages_text = "\n".join(parts)

    prompt = f"""
Tu reçois des lignes extraites de plusieurs pages d’un livre.

Ta tâche :
1. identifier uniquement les lignes qui appartiennent au sommaire,
2. ignorer les lignes qui appartiennent au contenu réel du livre,
3. indiquer la dernière page où le sommaire est encore présent.

Règles :
- conserve uniquement les entrées du sommaire,
- ignore les paragraphes narratifs,
- ignore les débuts de chapitres,
- ne reformule pas les lignes,
- retourne uniquement un JSON valide.

Format attendu :
{{
  "toc_end_page": 0,
  "valid_lines": []
}}

Contenu :
{pages_text}
"""
    return prompt


def filter_toc_with_ai(candidate_pages, llm_callable):
    prompt = build_toc_ai_prompt(candidate_pages)
    return llm_callable(prompt)