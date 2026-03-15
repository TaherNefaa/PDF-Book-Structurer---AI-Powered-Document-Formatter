from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from pathlib import Path
import subprocess
import tempfile


class GenerateurExport:
    def __init__(self, config, templates_dir: str = "templates"):
        self.config = config
        self.templates_dir = Path(templates_dir)
        self.templates_dir.mkdir(exist_ok=True)
        
    def generer(self, chunks, output_dir: str = "output"):
        """Génère tous les formats"""
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        resultats = {}
        
        if self.config.output_docx:
            from datetime import datetime
            timestamp = datetime.now().strftime("%H%M%S")
            docx_path = output_path / f"livre_{timestamp}.docx"
            
            try:
                self._generer_docx_pro(chunks, docx_path)
                resultats['docx'] = str(docx_path)
            except PermissionError:
                docx_path = output_path / f"livre_temp_{timestamp}.docx"
                self._generer_docx_pro(chunks, docx_path)
                resultats['docx'] = str(docx_path)
        
        if self.config.output_pdf:
            latex_path = output_path / "livre_source.tex"
            self._generer_latex(chunks, latex_path)
            pdf_path = output_path / "livre_final.pdf"
            success = self._compiler_latex(latex_path, pdf_path)
            if success:
                resultats['pdf'] = str(pdf_path)
        
        return resultats
    
    def _generer_docx_pro(self, chunks, chemin):
        """Génère Word avec mise en page professionnelle"""
        doc = Document()
        
        # Configuration marges
        section = doc.sections[0]
        section.top_margin = Cm(float(self.config.margin_top.replace('cm', '')))
        section.bottom_margin = Cm(float(self.config.margin_bottom.replace('cm', '')))
        section.left_margin = Cm(float(self.config.margin_left.replace('cm', '')))
        section.right_margin = Cm(float(self.config.margin_right.replace('cm', '')))
        
        # Style Normal
        style_normal = doc.styles['Normal']
        font = style_normal.font
        font.name = self.config.font_family
        font.size = Pt(self.config.body_font_size)
        
        pf = style_normal.paragraph_format
        pf.line_spacing = self.config.line_spacing
        pf.space_after = Pt(12)
        
        # Style Titre 1 (Chapitres) - Nouvelle page
        style_titre1 = doc.styles['Heading 1']
        style_titre1.font.name = self.config.font_family
        style_titre1.font.size = Pt(18)
        style_titre1.font.bold = True
        
        pf1 = style_titre1.paragraph_format
        pf1.page_break_before = True
        pf1.space_before = Pt(0)
        pf1.space_after = Pt(24)
        pf1.alignment = WD_ALIGN_PARAGRAPH.CENTER if self.config.chapter_style == "center" else WD_ALIGN_PARAGRAPH.LEFT
        
        # Style Titre 2
        style_titre2 = doc.styles['Heading 2']
        style_titre2.font.name = self.config.font_family
        style_titre2.font.size = Pt(14)
        style_titre2.font.bold = True
        pf2 = style_titre2.paragraph_format
        pf2.space_before = Pt(18)
        pf2.space_after = Pt(12)
        
        # Style Titre 3
        style_titre3 = doc.styles['Heading 3']
        style_titre3.font.name = self.config.font_family
        style_titre3.font.size = Pt(12)
        style_titre3.font.bold = True
        style_titre3.font.italic = True
        pf3 = style_titre3.paragraph_format
        pf3.space_before = Pt(12)
        pf3.space_after = Pt(6)
        
        # Génération
        premiere_page = True
        
        for chunk in chunks:
            niveau = chunk['niveau']
            titre = chunk['titre']
            contenu = chunk.get('contenu_nettoye', '')
            
            if premiere_page and niveau == 1:
                premiere_page = False
            
            # ⭐ TITRE SUR SA LIGNE PROPRE (pas dans un paragraphe existant)
            if niveau == 1:
                p = doc.add_heading(titre, level=1)
            elif niveau == 2:
                p = doc.add_heading(titre, level=2)
            elif niveau == 3:
                p = doc.add_heading(titre, level=3)
            else:
                p = doc.add_heading(titre, level=4)
            
            # ⭐ CONTENU : split par lignes puis regrouper par paragraphes logiques
            if contenu:
                lignes = contenu.split('\n')
                paragraphe_actuel = []
                
                for ligne in lignes:
                    ligne_strip = ligne.strip()
                    if not ligne_strip:
                        # Ligne vide = fin de paragraphe
                        if paragraphe_actuel:
                            texte_para = " ".join(paragraphe_actuel)
                            if len(texte_para) > 10:
                                p = doc.add_paragraph(texte_para)
                                if self.config.text_align == "justify":
                                    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                            paragraphe_actuel = []
                    else:
                        paragraphe_actuel.append(ligne_strip)
                
                # Dernier paragraphe
                if paragraphe_actuel:
                    texte_para = " ".join(paragraphe_actuel)
                    if len(texte_para) > 10:
                        p = doc.add_paragraph(texte_para)
                        if self.config.text_align == "justify":
                            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        
        doc.save(chemin)
    
    def _generer_latex(self, chunks, chemin):
        """Génère LaTeX avec mise en page professionnelle"""
        
        paper_size = {
            "A4": "a4paper",
            "A5": "a5paper"
        }.get(self.config.page_size, "a4paper")
        
        font_size = str(self.config.body_font_size) + "pt"
        
        lines = []
        lines.append("\\documentclass[" + font_size + ",{" + paper_size + "}]{book}")
        lines.append("")
        lines.append("\\usepackage[utf8]{inputenc}")
        lines.append("\\usepackage[T1]{fontenc}")
        lines.append("\\usepackage{lmodern}")
        lines.append("\\usepackage[")
        lines.append("    top=" + self.config.margin_top + ",")
        lines.append("    bottom=" + self.config.margin_bottom + ",")
        lines.append("    left=" + self.config.margin_left + ",")
        lines.append("    right=" + self.config.margin_right)
        lines.append("]{geometry}")
        lines.append("\\usepackage{setspace}")
        lines.append("\\setstretch{" + str(self.config.line_spacing) + "}")
        lines.append("\\usepackage{titlesec}")
        lines.append("\\usepackage{parskip}")
        lines.append("")
        lines.append("% Chapitres nouvelle page, centres")
        lines.append("\\titleformat{\\chapter}[display]")
        lines.append("    {\\normalfont\\huge\\bfseries\\centering}")
        lines.append("    {\\chaptertitlename\\ \\thechapter}{20pt}{\\Huge}")
        lines.append("\\titlespacing*{\\chapter}{0pt}{0pt}{30pt}")
        lines.append("")
        lines.append("% Sections")
        lines.append("\\titleformat{\\section}{\\Large\\bfseries}{\\thesection}{1em}{}")
        lines.append("\\titleformat{\\subsection}{\\large\\bfseries\\itshape}{\\thesubsection}{1em}{}")
        lines.append("")
        lines.append("\\begin{document}")
        lines.append("")
        lines.append("\\tableofcontents")
        lines.append("\\newpage")
        lines.append("")
        
        for chunk in chunks:
            niveau = chunk['niveau']
            titre = self._escape_latex(chunk['titre'])
            contenu = chunk.get('contenu_nettoye', '')
            
            if niveau == 1:
                lines.append("\\chapter{" + titre + "}")
            elif niveau == 2:
                lines.append("\\section{" + titre + "}")
            elif niveau == 3:
                lines.append("\\subsection{" + titre + "}")
            else:
                lines.append("\\subsubsection{" + titre + "}")
            
            lines.append("")
            
            if contenu:
                contenu_latex = self._escape_latex(contenu)
                lines.append(contenu_latex)
                lines.append("")
        
        lines.append("\\end{document}")
        
        latex = "\n".join(lines)
        
        with open(chemin, 'w', encoding='utf-8') as f:
            f.write(latex)
    
    def _escape_latex(self, text):
        """Echappe caracteres speciaux LaTeX"""
        if not text:
            return ""
        
        text = text.replace('\\', '\\textbackslash ')
        text = text.replace('&', '\\&')
        text = text.replace('%', '\\%')
        text = text.replace('$', '\\$')
        text = text.replace('#', '\\#')
        text = text.replace('_', '\\_')
        text = text.replace('{', '\\{')
        text = text.replace('}', '\\}')
        text = text.replace('~', '\\textasciitilde ')
        text = text.replace('^', '\\textasciicircum ')
        text = text.replace('\n\n', '\n\n\\par\n')
        
        return text
    
    def _compiler_latex(self, tex_path, pdf_path):
        """Compile LaTeX vers PDF"""
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                temp_tex = Path(tmpdir) / "livre.tex"
                temp_tex.write_text(tex_path.read_text(encoding='utf-8'), encoding='utf-8')
                
                for _ in range(2):
                    result = subprocess.run(
                        ['pdflatex', '-interaction=nonstopmode', 'livre.tex'],
                        cwd=tmpdir,
                        capture_output=True,
                        text=True,
                        timeout=120
                    )
                
                temp_pdf = Path(tmpdir) / "livre.pdf"
                if temp_pdf.exists():
                    pdf_path.write_bytes(temp_pdf.read_bytes())
                    return True
                return False
                
        except Exception as e:
            print(f"⚠️  Erreur LaTeX: {e}")
            return False