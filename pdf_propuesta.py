# pdf_propuesta.py — Convierte la propuesta (Markdown) en un PDF con diseño propio
# Autor: Ulises Sánchez Salvador

import re
from datetime import date

import markdown
from fpdf import FPDF, FontFace
from fpdf.enums import XPos, YPos

TINTA = (21, 18, 15)
CORAL = (226, 88, 62)
CREMA = (251, 247, 240)
GRIS = (120, 112, 102)

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

# Las fuentes estándar del PDF no tienen algunos símbolos: los sustituimos
REEMPLAZOS = {
    "€": " EUR", "“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-",
    "…": "...", "•": "-", "→": "->", "✓": "", "✔": "", "★": "*", "\u00a0": " ",
}


def _limpiar(texto):
    for original, nuevo in REEMPLAZOS.items():
        texto = texto.replace(original, nuevo)
    return texto.encode("latin-1", "ignore").decode("latin-1")


class _PDF(FPDF):
    def __init__(self, negocio, autor, contacto):
        super().__init__(format="A4")
        self.negocio, self.autor, self.contacto = negocio, autor, contacto
        self.set_margins(20, 20, 20)
        self.set_auto_page_break(True, margin=22)

    def header(self):
        if self.page_no() == 1:
            return
        self.set_font("Helvetica", "", 8)
        self.set_text_color(*GRIS)
        self.cell(0, 6, _limpiar(f"Propuesta de marketing · {self.negocio}"))
        self.set_draw_color(230, 221, 208)
        self.line(20, 27, 190, 27)
        self.ln(12)

    def footer(self):
        self.set_y(-14)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(*GRIS)
        self.cell(0, 6, _limpiar(f"{self.autor} · {self.contacto}"), new_x=XPos.LMARGIN, new_y=YPos.TOP)
        self.cell(0, 6, f"{self.page_no()} / {{nb}}", align="R")


def _portada(pdf, negocio, sector, ciudad):
    pdf.add_page()
    pdf.set_fill_color(*TINTA)
    pdf.rect(0, 0, 210, 92, style="F")
    pdf.set_fill_color(*CORAL)
    pdf.rect(20, 26, 14, 1.4, style="F")

    pdf.set_xy(20, 32)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(*CORAL)
    pdf.cell(0, 6, "PROPUESTA DE MARKETING DIGITAL", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_font("Times", "B", 30)
    pdf.set_text_color(*CREMA)
    pdf.multi_cell(170, 12, _limpiar(negocio), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    subtitulo = " · ".join(x for x in [sector, ciudad] if x)
    if subtitulo:
        pdf.set_font("Helvetica", "", 11)
        pdf.set_text_color(207, 198, 184)
        pdf.cell(0, 8, _limpiar(subtitulo), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    hoy = date.today()
    pdf.set_xy(20, 78)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(160, 151, 139)
    pdf.cell(0, 6, f"{hoy.day} de {MESES[hoy.month - 1]} de {hoy.year}")
    pdf.set_y(104)


def generar_pdf(texto_md, negocio, sector="", ciudad="", autor="", contacto=""):
    """Devuelve los bytes del PDF listo para descargar."""
    # 1) Elimina cualquier charla previa del agente antes de "## 1."
    m_inicio = re.search(r"(?m)^##\s+1\.", texto_md)
    if m_inicio:
        texto_md = texto_md[m_inicio.start():]
    else:
        texto_md = re.sub(r"\A\s*#\s+.+\n", "", texto_md)

    # 2) Ajusta listas anidadas de 2 espacios a 4 espacios
    texto_md = re.sub(r"(?m)^ {2}(?=([-*+]|\d+\.) )", "    ", texto_md)

    estilos = {
        "h1": FontFace(family="Times", emphasis="BOLD", color=TINTA, size_pt=20),
        "h2": FontFace(family="Times", emphasis="BOLD", color=TINTA, size_pt=17),
        "h3": FontFace(family="Helvetica", emphasis="BOLD", color=CORAL, size_pt=12),
        "h4": FontFace(family="Helvetica", emphasis="BOLD", color=TINTA, size_pt=11),
        "a": FontFace(color=CORAL),
    }

    pdf = _PDF(negocio, autor, contacto)
    _portada(pdf, negocio, sector, ciudad)
    pdf.set_font("Helvetica", "", 10.5)
    pdf.set_text_color(*TINTA)

    # 3) Divide por bloques "## " para evitar títulos huérfanos al final de página
    bloques = re.split(r"(?m)(?=^##\s+)", texto_md.strip())
    bloques = [b.strip() for b in bloques if b.strip()]

    try:
        for bloque in bloques:
            espacio_restante = pdf.page_break_trigger - pdf.get_y()
            # Si queda menos de 42 mm en la hoja, salta de página antes del título
            if bloque.startswith("## ") and espacio_restante < 42:
                pdf.add_page()
            html_bloque = _limpiar(markdown.markdown(bloque, extensions=["tables", "sane_lists"]))
            pdf.write_html(html_bloque, tag_styles=estilos, li_prefix_color=CORAL, table_line_separators=True)
    except Exception:
        pdf = _PDF(negocio, autor, contacto)
        _portada(pdf, negocio, sector, ciudad)
        pdf.set_font("Helvetica", "", 10.5)
        pdf.set_text_color(*TINTA)
        plano = _limpiar(re.sub(r"[#*_`>|]", "", texto_md))
        pdf.multi_cell(0, 5.5, plano)

    return bytes(pdf.output())