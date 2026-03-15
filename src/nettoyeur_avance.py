import re
from typing import List, Dict, Optional


class NettoyeurAvance:
    def __init__(self, config=None):
        self.config = config
        
    def nettoyer_chunks(self, chunks: List[Dict]) -> List[Dict]:
        """Nettoie tous les chunks"""
        chunks_nettoyes = []
        
        for chunk in chunks:
            texte_nettoye = self._nettoyer_chunk(
                chunk['contenu_brut'],
                chunk['titre']
            )
            
            chunk['contenu_nettoye'] = texte_nettoye
            del chunk['contenu_brut']
            
            chunks_nettoyes.append(chunk)
        
        return chunks_nettoyes
    
    def _nettoyer_chunk(self, texte: str, titre_attendu: str) -> str:
        """Nettoyage agressif d'un chunk"""
        lignes = texte.split('\n')
        lignes_nettoyees = []
        
        skip_titre = True
        header_patterns = set()
        footer_patterns = set()
        
        # Détection patterns répétitifs sur plusieurs pages
        if len(lignes) > 50:
            # Échantillonner début et fin de "pages" simulées
            page_size = len(lignes) // max(1, len(lignes) // 40)  # ~40 lignes par page
            
            for page_start in range(0, min(len(lignes) - 10, 200), page_size):
                # Header = 3 premières lignes
                header = tuple(lignes[page_start:page_start+3])
                if len(header[0].strip()) < 100:
                    header_patterns.add(header)
                
                # Footer = 3 dernières lignes
                footer = tuple(lignes[page_start+page_size-3:page_start+page_size])
                if len(footer[-1].strip()) < 100:
                    footer_patterns.add(footer)
        
        # Patterns textuels communs
        patterns_exclusion = [
            r'^\s*©\s*',  # Copyright
            r'^\s*©\s*\w+',  # © Nom
            r'^\s*Page\s*$',  # "Page" isolé
            r'^\s*Page\s+\d+',  # "Page 12"
            r'^\s*\d+\s*$',  # Numéro seul
            r'^\s*sur\s+\d+',  # "sur 97"
            r'^\s*\d+\s+sur\s+\d+',  # "12 sur 97"
            r'^\s*All\s*rights\s*reserved',  # Copyright
            r'^\s*Droits\s*réservés',
            r'^\s*ISBN',
            r'^\s*www\.\w+\.\w+',  # URLs
            r'^\s*\w+@\w+\.\w+',  # Emails
        ]
        
        for ligne in lignes:
            ligne_strip = ligne.strip()
            
            if not ligne_strip:
                continue
            
            # Ignorer lignes très courtes (souvent numéros/headers)
            if len(ligne_strip) < 3:
                continue
            
            # Ignorer patterns de copyright/page
            if any(re.match(p, ligne_strip, re.IGNORECASE) for p in patterns_exclusion):
                continue
            
            # Ignorer lignes qui ressemblent à header/footer détecté
            if self._est_header_footer(ligne_strip, header_patterns, footer_patterns):
                continue
            
            # Ignorer première occurrence du titre
            if skip_titre:
                sim = self._similarite(ligne_strip.lower(), titre_attendu.lower())
                if sim > 0.8:
                    skip_titre = False
                    continue
            
            lignes_nettoyees.append(ligne)
        
        # Reconstruction avec paragraphes propres
        return self._reconstruire_paragraphes(lignes_nettoyees)
    
    def _est_header_footer(self, ligne: str, headers: set, footers: set) -> bool:
        """Vérifie si ligne ressemble à un header/footer connu"""
        ligne_clean = ligne.strip().lower()
        
        # Vérifier similitude avec headers/footers détectés
        for header in headers:
            for h_line in header:
                if self._similarite(ligne_clean, h_line.lower()) > 0.85:
                    return True
        
        for footer in footers:
            for f_line in footer:
                if self._similarite(ligne_clean, f_line.lower()) > 0.85:
                    return True
        
        return False
    
    def _reconstruire_paragraphes(self, lignes: List[str]) -> str:
        """Reconstruit des paragraphes cohérents"""
        if not lignes:
            return ""
        
        paragraphes = []
        paragraphe_actuel = []
        
        for i, ligne in enumerate(lignes):
            ligne_strip = ligne.strip()
            
            # Détection fin de paragraphe :
            # - Ligne vide (déjà filtrée mais sécurité)
            # - Ligne très courte (moins de 50 caractères) = probablement titre ou séparateur
            # - Ligne finissant par . ! ? 
            # - Ligne suivante commence par majuscule et indentation différente
            
            paragraphe_actuel.append(ligne_strip)
            
            fin_paragraphe = False
            
            # Fin explicite
            if ligne_strip[-1] in '.!?':
                # Vérifier si ligne suivante existe et commence par majuscule
                if i + 1 < len(lignes):
                    suivante = lignes[i + 1].strip()
                    if suivante and suivante[0].isupper():
                        fin_paragraphe = True
                else:
                    fin_paragraphe = True
            
            # Ligne courte suivie de majuscule = nouveau paragraphe
            if i + 1 < len(lignes):
                suivante = lignes[i + 1].strip()
                if len(ligne_strip) < 60 and suivante and suivante[0].isupper():
                    fin_paragraphe = True
            
            if fin_paragraphe and paragraphe_actuel:
                paragraphes.append(" ".join(paragraphe_actuel))
                paragraphe_actuel = []
        
        # Dernier paragraphe
        if paragraphe_actuel:
            paragraphes.append(" ".join(paragraphe_actuel))
        
        # Joindre avec doubles sauts de ligne
        return "\n\n".join(paragraphes)
    
    def _similarite(self, a: str, b: str) -> float:
        """Similarité simple"""
        if not a or not b:
            return 0.0
        a, b = a.lower(), b.lower()
        a_set, b_set = set(a.split()), set(b.split())
        if not a_set or not b_set:
            return 0.0
        intersection = len(a_set & b_set)
        union = len(a_set | b_set)
        return intersection / union if union > 0 else 0.0