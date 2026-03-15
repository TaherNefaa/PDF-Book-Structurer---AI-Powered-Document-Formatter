from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple
from difflib import SequenceMatcher
import re
import statistics


@dataclass
class TitrePosition:
    titre_nettoye: str
    niveau: int
    page_sommaire: Optional[int]  # None si pas de numéro
    page_reelle: Optional[int] = None
    confiance: float = 0.0
    statut: str = "non_verifie"
    est_estime: bool = False  # NOUVEAU: True si position estimée


class MatcherDecoupeur:
    def __init__(self, tolerance_page: int = 5, seuil_similarite: float = 0.75):
        self.tolerance = tolerance_page
        self.seuil = seuil_similarite
        
    def matcher_et_decouper(self, 
                           structure_sommaire: List[Dict],
                           pages_contenu: List[Dict],
                           config=None) -> Tuple[List[TitrePosition], List[Dict]]:
        
        if config:
            self.tolerance = config.tolerance_page
            self.seuil = config.seuil_similarite
        
        # Détecter si sommaire a des numéros de page
        a_des_numeros = any(
            self._extraire_page_du_raw(item.get('raw', '')) is not None 
            for item in structure_sommaire
        )
        
        if a_des_numeros:
            # Mode normal: avec numéros page
            titres_positions = self._traiter_avec_numeros(structure_sommaire)
        else:
            # Mode estimation: sans numéros page
            titres_positions = self._traiter_sans_numeros(structure_sommaire, len(pages_contenu))
        
        # Vérification position réelle (même logique pour les deux modes)
        for tp in titres_positions:
            page_trouvee, confiance = self._trouver_titre_dans_pages(
                tp.titre_nettoye,
                tp.page_sommaire or 1,  # Si None, commence page 1
                pages_contenu
            )
            
            if page_trouvee:
                tp.page_reelle = page_trouvee
                # Confiance plus basse si position était estimée
                base_confiance = 0.9 if not tp.est_estime else 0.7
                tp.confiance = confiance * base_confiance
                
                if abs(page_trouvee - (tp.page_sommaire or page_trouvee)) <= 2:
                    tp.statut = "confirme"
                else:
                    tp.statut = "corrige"
            else:
                # Fallback: utiliser page estimée/sommaire
                tp.page_reelle = tp.page_sommaire or 1
                tp.confiance = 0.3
                tp.statut = "perdu"
        
        # Création chunks
        chunks = self._creer_chunks(titres_positions, pages_contenu, config)
        
        return titres_positions, chunks
    
    def _traiter_avec_numeros(self, structure: List[Dict]) -> List[TitrePosition]:
        """Mode standard: numéros de page présents"""
        titres = []
        
        for i, item in enumerate(structure):
            page = self._extraire_page_du_raw(item.get('raw', ''))
            
            # Si pas de page dans cette ligne, interpoler
            if page is None and i > 0:
                page = self._interpoler_page(titres, structure, i)
            
            tp = TitrePosition(
                titre_nettoye=item['title'],
                niveau=item['level'],
                page_sommaire=page or 1,
                est_estime=False
            )
            titres.append(tp)
        
        return titres
    
    def _traiter_sans_numeros(self, structure: List[Dict], total_pages: int) -> List[TitrePosition]:
        """
        Mode estimation: pas de numéros de page dans sommaire
        Stratégie: répartition proportionnelle avec ajustement par niveau
        """
        titres = []
        nb_titres = len(structure)
        
        if nb_titres == 0:
            return []
        
        # Estimation base: répartition égale
        pages_par_titre = total_pages // nb_titres
        
        # Ajustement: chapitres (niveau 1) plus longs que sections
        poids = []
        for item in structure:
            niveau = item['level']
            if niveau == 1:
                poids.append(3.0)  # Chapitre = 3x plus long
            elif niveau == 2:
                poids.append(1.5)  # Section = 1.5x
            else:
                poids.append(1.0)  # Sous-section = normal
        
        # Normaliser poids en pages
        total_poids = sum(poids)
        pages_allouees = []
        pages_utilisees = 0
        
        for i, poids_item in enumerate(poids[:-1]):  # Tous sauf dernier
            ratio = poids_item / total_poids
            pages = max(5, int(total_pages * ratio))  # Min 5 pages
            pages_allouees.append(pages)
            pages_utilisees += pages
        
        # Dernier prend le reste
        pages_allouees.append(total_pages - pages_utilisees)
        
        # Calculer pages de début cumulées
        page_courante = 1
        for i, (item, pages_chunk) in enumerate(zip(structure, pages_allouees)):
            # Ajustement: titre de chapitre souvent en début
            if item['level'] == 1 and i > 0:
                page_courante += 2  # Espacement chapitres
            
            tp = TitrePosition(
                titre_nettoye=item['title'],
                niveau=item['level'],
                page_sommaire=page_courante,
                est_estime=True  # FLAG IMPORTANT
            )
            titres.append(tp)
            
            page_courante += pages_chunk
        
        return titres
    
    def _interpoler_page(self, titres_precedents: List[TitrePosition], 
                        structure: List[Dict], index: int) -> int:
        """Interpole page manquante entre valeurs connues"""
        # Chercher dernier avec page connue
        dernier_connu = None
        for t in reversed(titres_precedents):
            if t.page_sommaire is not None:
                dernier_connu = t.page_sommaire
                break
        
        # Chercher prochain avec page connue
        prochain_connu = None
        for j in range(index + 1, len(structure)):
            page = self._extraire_page_du_raw(structure[j].get('raw', ''))
            if page is not None:
                prochain_connu = page
                break
        
        if dernier_connu and prochain_connu:
            # Interpolation linéaire
            ecart = prochain_connu - dernier_connu
            nb_intermediaires = index - len(titres_precedents) + 1
            return dernier_connu + (ecart // (nb_intermediaires + 1))
        
        elif dernier_connu:
            return dernier_connu + 10  # Estimation +10 pages
        
        return 1
    
    def _extraire_page_du_raw(self, raw_line: str) -> Optional[int]:
        """Extrait numéro page ou None"""
        if not raw_line:
            return None
        
        # Pattern: "Titre ................... 45"
        match = re.search(r'(?:\.{2,}|\s{3,})(\d+)\s*$', raw_line)
        if match:
            return int(match.group(1))
        
        # Pattern: "45 Titre" (page au début)
        match = re.search(r'^(\d+)\s+[A-Z]', raw_line)
        if match:
            return int(match.group(1))
        
        # Pattern: "(p.45)" ou "[45]" en fin
        match = re.search(r'[\(\[](?:p\.?)?\s*(\d+)[\)\]]\s*$', raw_line)
        if match:
            return int(match.group(1))
        
        return None
    
    def _trouver_titre_dans_pages(self, 
                                   titre: str, 
                                   page_attendue: int,
                                   pages: List[Dict]) -> Tuple[Optional[int], float]:
        """Cherche titre dans pages autour de page_attendue"""
        # Élargir tolerance si position estimée
        tolerance = self.tolerance * 2  # 2x plus large sans numéros
        
        debut = max(0, page_attendue - tolerance - 1)
        fin = min(len(pages), page_attendue + tolerance)
        
        meilleure_page = None
        meilleur_score = 0.0
        
        titre_clean = titre.lower().strip()
        
        for i in range(debut, fin):
            page_text = pages[i]['text']
            lignes = page_text.split('\n')
            
            # Chercher dans premières lignes
            for ligne in lignes[:40]:  # Élargi à 40 lignes
                score = self._calculer_similarite(titre_clean, ligne.lower())
                
                # Bonus si ressemble à titre
                ligne_strip = ligne.strip()
                if 5 < len(ligne_strip) < 120:
                    score += 0.05
                
                # Bonus si majuscules (probablement titre)
                if ligne_strip.isupper():
                    score += 0.1
                
                if score > meilleur_score and score >= self.seuil:
                    meilleur_score = score
                    meilleure_page = i + 1
        
        return meilleure_page, meilleur_score
    
    def _calculer_similarite(self, a: str, b: str) -> float:
        """Similarité fuzzy"""
        a = re.sub(r'[^\w\s]', '', a)
        b = re.sub(r'[^\w\s]', '', b)
        return SequenceMatcher(None, a, b).ratio()
    
    def _creer_chunks(self, 
                     titres: List[TitrePosition], 
                     pages: List[Dict],
                     config) -> List[Dict]:
        """Découpe en chunks"""
        chunks = []
        max_pages = config.max_pages_chunk if config else 50
        
        for i, titre in enumerate(titres):
            page_debut = titre.page_reelle or titre.page_sommaire or 1
            
            # Page de fin
            if i + 1 < len(titres):
                page_fin = (titres[i + 1].page_reelle or titres[i + 1].page_sommaire or page_debut) - 1
            else:
                page_fin = len(pages)
            
            # Limite taille
            if page_fin - page_debut > max_pages:
                page_fin = page_debut + max_pages - 1
            
            # Extraction contenu
            contenu_brut = []
            for p in range(page_debut - 1, min(page_fin, len(pages))):
                contenu_brut.append(pages[p]['text'])
            
            texte_complet = '\n'.join(contenu_brut)
            
            chunks.append({
                'titre': titre.titre_nettoye,
                'niveau': titre.niveau,
                'page_debut': page_debut,
                'page_fin': page_fin,
                'page_sommaire_originale': titre.page_sommaire,
                'page_estimee': titre.est_estime,
                'confiance_position': titre.confiance,
                'statut': titre.statut,
                'contenu_brut': texte_complet,
                'nb_pages': page_fin - page_debut + 1
            })
        
        return chunks