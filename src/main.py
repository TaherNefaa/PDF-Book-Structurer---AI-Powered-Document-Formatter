#!/usr/bin/env python3
import json
import sys
from pathlib import Path

# Chemin racine projet
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Imports
from src.config_loader import load_config
from src.pdf_reader import extract_pages_text
from src.toc_selector import get_candidate_toc_pages
from src.toc_ai_filter import filter_toc_with_ai
from src.toc_cleaner import clean_toc_lines
from src.matcher_decoupeur import MatcherDecoupeur
from src.nettoyeur_avance import NettoyeurAvance
from src.generateur_export import GenerateurExport
from src.llm_client import call_groq_json


def main():
    # Chemins
    config_path = PROJECT_ROOT / "config" / "style.json"
    input_path = PROJECT_ROOT / "input" / "book.pdf"
    output_dir = PROJECT_ROOT / "output"
    templates_dir = PROJECT_ROOT / "templates"
    
    output_dir.mkdir(exist_ok=True)
    templates_dir.mkdir(exist_ok=True)
    
    # Vérifications
    if not input_path.exists():
        print(f"❌ Placez votre fichier PDF dans {input_path}")
        return
    
    if not config_path.exists():
        print(f"❌ Créez le fichier config: {config_path}")
        return
    
    print("⚙️  Chargement configuration...")
    config = load_config(str(config_path))
    
    print(f"📖 Extraction de {input_path.name}...")
    all_pages = extract_pages_text(str(input_path))
    print(f"   ✓ {len(all_pages)} pages extraites")
    
    print("\n🔍 Détection du sommaire...")
    candidate_pages = get_candidate_toc_pages(all_pages, config)
    
    if not candidate_pages:
        print("❌ Aucun sommaire détecté.")
        return
    
    print(f"   ✓ Pages candidates: {[p['page_number'] for p in candidate_pages]}")
    
    print("\n🤖 Analyse IA du sommaire (Groq)...")
    
    try:
        result = filter_toc_with_ai(candidate_pages, call_groq_json)
    except ValueError as e:
        print(f"\n❌ Erreur API: {e}")
        print("\n💡 Solutions:")
        print("   1. Créer fichier .env à la racine avec:")
        print("      GROQ_API_KEY=gsk_votre_cle")
        print("   2. Ou exécuter: set GROQ_API_KEY=gsk_votre_cle")
        print("   3. Obtenir clé gratuite: https://console.groq.com/keys")
        return
    
    toc_end = result.get("toc_end_page", "inconnu")
    print(f"   ✓ Dernière page du sommaire: {toc_end}")
    
    print("\n🧹 Structuration des entrées...")
    structure = clean_toc_lines(result.get("valid_lines", []))
    print(f"   ✓ {len(structure)} entrées structurées")
    
    # Détection mode
    a_des_numeros = any(
        _has_page_number(line) 
        for line in result.get("valid_lines", [])
    )
    
    if not a_des_numeros:
        print("   ⚠️  Mode: SANS numéros de page détectés")
        print("      → Positions estimées par répartition proportionnelle")
    else:
        print("   ✓ Mode: AVEC numéros de page")
    
    for s in structure[:5]:
        titre_affiche = s['title'][:50]
        if len(s['title']) > 50:
            titre_affiche += "..."
        print(f"      N{s['level']}: {titre_affiche}")
    
    if len(structure) > 5:
        print(f"      ... et {len(structure) - 5} autres")
    
    print("\n🔗 Vérification des positions...")
    matcher = MatcherDecoupeur()
    titres_verifies, chunks = matcher.matcher_et_decouper(structure, all_pages, config)
    
    # Stats
    confirme = sum(1 for t in titres_verifies if t.statut == "confirme")
    corrige = sum(1 for t in titres_verifies if t.statut == "corrige")
    perdu = sum(1 for t in titres_verifies if t.statut == "perdu")
    estimes = sum(1 for t in titres_verifies if t.est_estime)
    
    print(f"   ✓ Positions: {confirme} confirmées, {corrige} corrigées, {perdu} perdues")
    if estimes > 0:
        print(f"   ⚠️  {estimes} positions étaient estimées")
    
    # Sauvegarde structure
    structure_file = output_dir / "structure_verifiee.json"
    with open(structure_file, "w", encoding="utf-8") as f:
        json.dump([{
            "titre": t.titre_nettoye,
            "niveau": t.niveau,
            "page_sommaire": t.page_sommaire,
            "page_reelle": t.page_reelle,
            "est_estimee": t.est_estime,
            "confiance": t.confiance,
            "statut": t.statut
        } for t in titres_verifies], f, ensure_ascii=False, indent=2)
    
    print("\n🧼 Nettoyage des contenus...")
    nettoyeur = NettoyeurAvance(config)
    chunks = nettoyeur.nettoyer_chunks(chunks)
    print(f"   ✓ {len(chunks)} chunks nettoyés")
    
    # Sauvegarde chunks
    chunks_file = output_dir / "chunks.json"
    with open(chunks_file, "w", encoding="utf-8") as f:
        chunks_save = [{
            "titre": c["titre"],
            "niveau": c["niveau"],
            "page_debut": c["page_debut"],
            "page_fin": c["page_fin"],
            "page_estimee": c.get("page_estimee", False),
            "confiance": c["confiance_position"],
            "statut": c["statut"],
            "apercu": c["contenu_nettoye"][:200] + "..." if len(c["contenu_nettoye"]) > 200 else c["contenu_nettoye"]
        } for c in chunks]
        json.dump(chunks_save, f, ensure_ascii=False, indent=2)
    
    print("\n📦 Génération des fichiers...")
    generateur = GenerateurExport(config, str(templates_dir))
    resultats = generateur.generer(chunks, str(output_dir))
    
    print("\n✅ Fichiers générés:")
    for format_type, chemin in resultats.items():
        chemin_path = Path(chemin)
        if chemin_path.exists():
            taille = chemin_path.stat().st_size / 1024
            print(f"   • {format_type.upper()}: {chemin_path.name} ({taille:.1f} KB)")
    
    print(f"\n🎉 Terminé! Consultez {output_dir}/")


def _has_page_number(line):
    """Détecte si ligne contient numéro de page"""
    import re
    patterns = [
        r'\d+\s*$',
        r'\.{2,}\s*\d+',
        r'p\.?\s*\d+',
        r'page\s+\d+',
    ]
    line_lower = line.lower()
    return any(re.search(p, line_lower) for p in patterns)


if __name__ == "__main__":
    main()