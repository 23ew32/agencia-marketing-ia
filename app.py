# app.py — Auditor de Marketing Local (interfaz Streamlit)
# Autor: Ulises Sánchez Salvador

import base64
import json
import os
import re
import time
from datetime import date

import streamlit as st
import streamlit.components.v1 as components

from agencia import agencia, leer_web_limpia, cambiar_modelo, MODELO_PRINCIPAL, MODELO_RESPALDO
from pdf_propuesta import generar_pdf

# ------------------------------------------------------------------
# Tus datos
# ------------------------------------------------------------------
AUTOR = "Ulises Sánchez Salvador"
LINKEDIN = "https://www.linkedin.com/in/ulises-s%C3%A1nchez-salvador-8ab450374/"
EMAIL = "uli86788@gmail.com"
GITHUB = "https://github.com/23ew32/agencia-marketing-ia"
FOTO = "foto.jpg"  # pon una foto tuya con este nombre junto a app.py

LIMITE_DIARIO = 15
ARCHIVO_CONTADOR = "uso_diario.json"
ARCHIVO_EJEMPLO = "ejemplo_propuesta.md"

EJEMPLO = {
    "negocio": "Goiko",
    "web": "https://www.goiko.com",
    "sector": "Restaurante",
    "ciudad": "Madrid",
}
CAMPOS_EJEMPLO = ["negocio", "web", "sector", "ciudad"]

SECTORES = [
    "Restaurante", "Clínica dental", "Fisioterapia", "Gimnasio",
    "Taller mecánico", "Academia", "Peluquería", "Tienda online",
]

FASES = [
    ("Análisis web", "Auditando oferta, propuesta de valor y fricciones de conversión"),
    ("Competencia", "Detectando ventajas reales, brechas y huecos de mercado"),
    ("Estrategia", "Definiendo segmento rentable, objeciones y ángulos de venta"),
    ("SEO local", "Mapeando búsquedas transaccionales y palancas en Google Maps"),
    ("Copy", "Redactando anuncios de respuesta directa, posts y secuencia email"),
    ("Revisión", "Auditando veracidad, ortografía y estructura ejecutiva"),
]

# Ejemplo ilustrativo de lo que entrega cada fase (clínica dental ficticia)
SALIDAS_PASOS = {
    "Análisis web": """
<div class="sal-tit">Qué detecta en la web</div>
<ul><li><b>Vende:</b> implantes, ortodoncia invisible y limpiezas.</li>
<li><b>Se dirige a:</b> familias y adultos en entorno urbano.</li>
<li><b>Punto débil:</b> la portada no enseña reseñas ni cómo pedir cita.</li></ul>""",
    "Competencia": """
<div class="sal-tit">Benchmarking competitivo</div>
<ul><li><b>Mejor que rivales:</b> explican cada tratamiento sin tecnicismos.</li>
<li><b>Peor que rivales:</b> sin financiación visible ni cita online en 1 clic.</li>
<li><b>Diferenciación:</b> primera revisión diagnóstica con escáner 3D sin compromiso.</li></ul>""",
    "Estrategia": """
<div class="sal-tit">Cliente ideal y propuesta de valor</div>
<p>Adulto de 30 a 45 años, con hijos y poco tiempo, que retrasa el dentista por miedo.</p>
<div class="cita">«El dentista al que tus hijos no tienen miedo.»</div>""",
    "SEO local": """
<div class="sal-tit">Búsquedas que debería ganar</div>
<div class="kw">dentista urgencias madrid</div><div class="kw">ortodoncia invisible precio</div>
<div class="kw">dentista infantil cerca de mí</div>
<p class="nota">+ Acción en Google Maps: subir fotos reales del equipo y responder todas las reseñas.</p>""",
    "Copy": """
<div class="sal-tit">Anuncio de Meta Ads</div>
<div class="anuncio"><div class="an-cab"><span class="logo">CD</span><div><b>Clínica Dental</b><br><small>Publicidad</small></div></div>
<p>¿Llevas meses posponiendo la revisión? Te atendemos sin prisas y te explicamos todo antes de empezar.</p>
<div class="an-pie"><b>Sonríe sin miedo al dentista</b><span>Pedir cita</span></div></div>""",
    "Revisión": """
<div class="sal-tit">Qué corrige antes de entregar</div>
<ul><li><s>«20 % de descuento en tu primera visita»</s>: eliminado, no aparece en la web.</li>
<li>Titular recortado de 47 a 28 caracteres (máximo 40).</li>
<li>«Proximamente» → «próximamente».</li></ul>""",
}


# ------------------------------------------------------------------
# Contador de usos diarios
# ------------------------------------------------------------------
def obtener_usos_hoy():
    try:
        with open(ARCHIVO_CONTADOR, "r", encoding="utf-8") as f:
            datos = json.load(f)
        if datos.get("fecha") == str(date.today()):
            return datos.get("usos", 0)
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    return 0


def sumar_uso_hoy():
    usos = obtener_usos_hoy() + 1
    with open(ARCHIVO_CONTADOR, "w", encoding="utf-8") as f:
        json.dump({"fecha": str(date.today()), "usos": usos}, f)


# ------------------------------------------------------------------
# Estado y callbacks
# ------------------------------------------------------------------
for clave, valor in {
    "negocio": "", "web": "", "web_competencia": "", "sector": "", "ciudad": "",
    "comparar": False, "historial": [], "activa": None, "tecleo": None,
    "desplazar": 0, "aviso": None,
}.items():
    st.session_state.setdefault(clave, valor)


def ir_al_formulario():
    st.session_state.desplazar += 1


def sector_desde_portada():
    elegido = st.session_state.get("pill_hero")
    if elegido:
        st.session_state.sector = elegido
        st.session_state.pill_sector = elegido
        st.session_state.pill_hero = None
        ir_al_formulario()


def elegir_sector():
    if st.session_state.get("pill_sector"):
        st.session_state.sector = st.session_state.pill_sector


def cargar_ejemplo():
    for campo in CAMPOS_EJEMPLO:
        st.session_state[campo] = ""
    st.session_state.comparar = False
    st.session_state.web_competencia = ""
    st.session_state.pill_sector = None
    st.session_state.tecleo = 0  # arranca la animación de escritura


def limpiar_formulario():
    for clave in ["negocio", "web", "web_competencia", "sector", "ciudad"]:
        st.session_state[clave] = ""
    st.session_state.comparar = False
    st.session_state.pill_sector = None
    ir_al_formulario()


def normalizar_url(url):
    url = url.strip()
    if url and not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url


# ------------------------------------------------------------------
# Utilidades de presentación
# ------------------------------------------------------------------
# Mensajes que van rotando mientras trabaja cada agente, para que se vea que la app sigue viva
MENSAJES_FASE = {
    "Análisis web": ["Leyendo la web del negocio", "Buscando qué vende y a quién", "Detectando qué frena a sus clientes"],
    "Competencia": ["Comparando con el resto del sector", "Buscando en qué destaca", "Pensando cómo diferenciarlo"],
    "Estrategia": ["Definiendo el cliente ideal", "Detectando sus objeciones de compra", "Eligiendo los ángulos de venta"],
    "SEO local": ["Buscando palabras clave con intención de compra", "Revisando su presencia en Google", "Preparando acciones de posicionamiento"],
    "Copy": ["Redactando los anuncios de Meta", "Escribiendo los posts de Instagram", "Preparando el email de bienvenida"],
    "Revisión": ["Revisando ortografía y titulares", "Quitando datos que no estén en la web", "Montando el documento final"],
}
AVISO_LARGO_SEG = 150  # a partir de aquí sale el aviso de que está tardando más de lo normal


def html_fases(hechas, nota_extra="", segs_transcurridos=0):
    total = len(FASES)
    agente_actual = FASES[hechas][0] if hechas < total else "Completado"

    # La barra avanza sola despacio dentro de la fase actual, sin pasar nunca al tramo de la siguiente
    if hechas < total:
        desde = max(2, int(hechas / total * 100))
        hasta = int((hechas + 1) / total * 100) - 3
    else:
        desde = hasta = 100

    # Texto de debajo de la barra: aviso concreto (reintentos) o mensajes que van rotando
    if nota_extra:
        detalle = f'<span class="msg-fijo">{nota_extra}</span>'
    elif hechas < total:
        detalle = "".join(f'<span class="msg-rota m{i}">{m}</span>' for i, m in enumerate(MENSAJES_FASE[agente_actual]))
    else:
        detalle = '<span class="msg-fijo">Preparando el informe final y el PDF</span>'

    espera_aviso = max(0, AVISO_LARGO_SEG - segs_transcurridos)

    tarjetas = []
    for i, (titulo, texto) in enumerate(FASES):
        if i < hechas:
            estado, marca = "hecha", "✓"
        elif i == hechas:
            estado, marca = "activa", str(i + 1)
        else:
            estado, marca = "pendiente", str(i + 1)
        tarjetas.append(
            f'<div class="fase {estado}"><div class="marca">{marca}</div>'
            f'<div class="ftit">{titulo}</div><div class="ftxt">{texto}</div></div>'
        )

    barra = f"""
<div class="progreso" style="--desde:{desde}%;--hasta:{hasta}%;--s0:{segs_transcurridos};--espera-aviso:{espera_aviso}s;">
  <div class="prog-cab">
    <span class="prog-fase">Fase {min(hechas + 1, total)} de {total}: {agente_actual}</span>
    <span class="prog-tiempo">Llevas <span class="reloj"></span> s · suele tardar entre 2 y 5 min</span>
  </div>
  <div class="prog-pista"><div class="prog-relleno"></div></div>
  <div class="prog-detalle">{detalle}</div>
  <div class="prog-aviso">Está tardando más de lo normal, pero sigue trabajando. No cierres ni recargues la página.</div>
</div>
"""
    return barra + '<div class="fases">' + "".join(tarjetas) + "</div>"


def normalizar_markdown(texto):
    m_inicio = re.search(r"(?m)^(?:#{1,3}\s*|\*\*)?1\.\s+", texto)
    if m_inicio:
        texto = texto[m_inicio.start():]
    return re.sub(
        r"(?m)^(?:#{1,3}\s*|\*\*)?([1-9]\.\s+[^\n*]+?)(?:\*\*)?\s*$",
        r"## \1",
        texto,
    )


def dividir_secciones(texto):
    patron = re.compile(r"^#{1,3}\s*(\d+\.?\s*.+)$", re.MULTILINE)
    encontradas = list(patron.finditer(texto))
    if len(encontradas) < 4:
        return None
    secciones = []
    for i, m in enumerate(encontradas):
        fin = encontradas[i + 1].start() if i + 1 < len(encontradas) else len(texto)
        titulo = re.sub(r"^\d+\.?\s*", "", m.group(1)).strip(" *")
        secciones.append((titulo, texto[m.end():fin].strip()))
    return secciones


@st.cache_data(show_spinner=False)
def pdf_en_cache(texto, negocio, sector, ciudad):
    return bytes(generar_pdf(texto, negocio, sector, ciudad, autor=AUTOR, contacto=EMAIL))


def mostrar_propuesta(texto, negocio, clave, sector="", ciudad=""):
    secciones = dividir_secciones(texto)
    if secciones:
        pestanas = st.tabs([t for t, _ in secciones] + ["Documento completo"])
        for pestana, (_, contenido) in zip(pestanas, secciones):
            with pestana:
                st.markdown(contenido)
        with pestanas[-1]:
            st.markdown(texto)
    else:
        st.markdown(texto)

    nombre = "".join(c if c.isalnum() else "_" for c in negocio.lower())
    try:
        datos_pdf = bytes(pdf_en_cache(texto, negocio, sector, ciudad))
    except Exception:
        st.warning("No se ha podido preparar el PDF de esta propuesta.")
        return
    st.download_button(
        "Descargar propuesta en PDF", data=datos_pdf, file_name=f"propuesta_{nombre}.pdf",
        mime="application/pdf", key=clave, type="primary", use_container_width=True,
    )


ESPERAS = [8, 20]  # segundos antes de cada reintento con el mismo modelo


def ejecutar_agencia(inputs, zona):
    t0 = time.time()
    modelos = [MODELO_PRINCIPAL] + ([MODELO_RESPALDO] if MODELO_RESPALDO else [])
    ultimo_error = None

    for n_modelo, modelo in enumerate(modelos):
        cambiar_modelo(modelo)  # cada análisis empieza siempre con el modelo principal
        for intento in range(len(ESPERAS) + 1):
            progreso = {"hechas": 0}
            zona.markdown(html_fases(0, segs_transcurridos=int(time.time() - t0)), unsafe_allow_html=True)

            def al_terminar_tarea(_salida):
                progreso["hechas"] += 1
                try:
                    zona.markdown(
                        html_fases(progreso["hechas"], segs_transcurridos=int(time.time() - t0)),
                        unsafe_allow_html=True,
                    )
                except Exception:
                    pass

            try:
                agencia.task_callback = al_terminar_tarea
            except Exception:
                pass

            try:
                return agencia.kickoff(inputs=inputs)
            except Exception as e:
                msg = str(e)
                es_temporal = any(k in msg for k in ("503", "UNAVAILABLE", "high demand", "429", "RESOURCE_EXHAUSTED"))
                if not es_temporal:
                    raise
                ultimo_error = e

                if intento < len(ESPERAS):
                    espera = ESPERAS[intento]
                    aviso = f"Gemini está saturado. Reintentando automáticamente en {espera} segundos..."
                elif n_modelo < len(modelos) - 1:
                    espera = 3
                    aviso = "El modelo principal sigue saturado. Cambiando al modelo de respaldo..."
                else:
                    break

                zona.markdown(
                    html_fases(progreso["hechas"], aviso, segs_transcurridos=int(time.time() - t0)),
                    unsafe_allow_html=True,
                )
                time.sleep(espera)

    raise ultimo_error


def foto_html():
    if not os.path.exists(FOTO):
        return ""
    with open(FOTO, "rb") as f:
        datos = base64.b64encode(f.read()).decode()
    tipo = "png" if FOTO.lower().endswith(".png") else "jpeg"
    return f'<img class="foto" src="data:image/{tipo};base64,{datos}" alt="{AUTOR}">'


# ------------------------------------------------------------------
# Página y estilos
# ------------------------------------------------------------------
st.set_page_config(
    page_title="Auditor de Marketing Local · Ulises Sánchez",
    page_icon=":material/insights:",
    layout="centered",
)

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,400;0,9..144,600;1,9..144,400&family=Inter:wght@400;500;600;700&display=swap');
:root { --tinta:#15120f; --crema:#f6f1e8; --coral:#e2583e; --coral-claro:#fde8de; --salvia:#e4ece1;
        --gris:#5f574e; --borde:#d6cfc4; --borde-suave:#e6ddd0; }
html, body, .stApp, .stMarkdown, input, button, textarea { font-family:'Inter', sans-serif !important; }
.stApp { background:linear-gradient(var(--tinta) 0 120px, var(--crema) 120px) !important; overflow-x:hidden; }
.stApp, .stApp p, .stApp li, .stApp label, .stApp span, .stApp h1, .stApp h2, .stApp h3, .stApp h4 { color:var(--tinta); }
[data-testid="stHeader"], [data-testid="stDecoration"], [data-testid="stToolbar"], #MainMenu, footer { display:none !important; }
[data-testid="stMainBlockContainer"], .block-container { max-width:1040px; padding-top:0 !important; padding-bottom:0 !important; }
[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] { gap:0 !important; }
iframe[height="0"] { display:block; }

/* Bandas a todo el ancho */
.st-key-hero, .st-key-pasos, .st-key-analiza, .st-key-resultado, .st-key-sobre {
  padding:4.5rem 0 4rem 0; gap:1rem; clip-path:inset(0 -100vmax); }
.st-key-hero { background:var(--tinta); box-shadow:0 0 0 100vmax var(--tinta); padding:4.5rem 0 5rem 0; }
.st-key-pasos { background:var(--crema); box-shadow:0 0 0 100vmax var(--crema); }
.st-key-analiza { background:var(--coral-claro); box-shadow:0 0 0 100vmax var(--coral-claro); }
.st-key-resultado { background:var(--salvia); box-shadow:0 0 0 100vmax var(--salvia); }
.st-key-sobre { background:var(--tinta); box-shadow:0 0 0 100vmax var(--tinta); padding-bottom:2.5rem; }

@keyframes subir { from { opacity:0; transform:translateY(18px); } to { opacity:1; transform:none; } }
@keyframes flotar { 0%,100% { transform:rotate(1.5deg) translateY(0); } 50% { transform:rotate(1.5deg) translateY(-8px); } }
@keyframes latido { 0%,100% { box-shadow:0 0 0 0 rgba(226,88,62,.45); } 50% { box-shadow:0 0 0 10px rgba(226,88,62,0); } }
@keyframes aparecer { from { opacity:0; transform:translateY(6px); } to { opacity:1; transform:none; } }

/* Hero */
.kicker { font-size:.8rem; font-weight:600; color:var(--coral) !important; margin-bottom:1rem; }
.st-key-hero h1, .st-key-hero h1 span { color:#fbf7f0 !important; }
.st-key-hero h1 { font-family:'Fraunces', serif !important; font-weight:600; font-size:3.3rem; line-height:1.03;
  letter-spacing:-.02em; margin:0 0 1.2rem 0; padding:0; animation:subir .8s ease both; }
.st-key-hero h1 em, .st-key-hero h1 em * { font-style:italic; color:var(--coral) !important; font-weight:400; }
.st-key-hero .lead { font-size:1.06rem; line-height:1.65; color:#cfc6b8 !important; margin-bottom:1.6rem; animation:subir .8s .15s ease both; }
.st-key-hero .mini { font-size:.82rem; color:#8d8477 !important; margin:1.4rem 0 .5rem 0; }
.st-key-hero button[data-variant="pills"] { background:transparent !important; border:1px solid #3a342e !important; }
.st-key-hero button[data-variant="pills"] * { color:#e9e2d6 !important; }
.st-key-hero button[data-variant="pills"]:hover { border-color:var(--coral) !important; background:#211c18 !important; }

/* Vista previa del producto */
.preview { background:#fff; border-radius:18px; box-shadow:0 40px 70px -30px rgba(0,0,0,.7); overflow:hidden;
  animation:flotar 7s ease-in-out infinite; }
.pv-barra { display:flex; justify-content:space-between; align-items:center; padding:.75rem 1.1rem; background:#f3eee6; border-bottom:1px solid var(--borde-suave); }
.pv-barra span { font-size:.76rem; color:var(--gris) !important; font-family:ui-monospace, Menlo, monospace !important; }
.pv-barra .etq { font-family:'Inter', sans-serif !important; background:#fff; border:1px solid var(--borde-suave); border-radius:999px; padding:.15rem .6rem; }
.pv-cuerpo { padding:1.2rem 1.3rem 1.3rem 1.3rem; }
.pv-sec { font-size:.72rem; font-weight:700; color:var(--coral) !important; margin:0 0 .35rem 0; }
.pv-cuerpo p { font-size:.86rem; line-height:1.5; margin:0 0 1rem 0; color:#3b352f !important; }
.pv-kws { display:flex; flex-wrap:wrap; gap:.35rem; margin-bottom:1rem; }
.pv-kws span { font-size:.76rem; background:var(--salvia); border-radius:6px; padding:.25rem .5rem; }
.pv-ad { border:1px solid var(--borde-suave); border-radius:12px; overflow:hidden; }
.pv-ad .img { height:62px; background:linear-gradient(120deg, #f6d9cc, #e9efe6); }
.pv-ad .pv-pie { display:flex; justify-content:space-between; align-items:center; padding:.6rem .8rem; background:#faf7f2; }
.pv-ad .pv-pie b { font-size:.84rem; }
.pv-ad .pv-pie span { font-size:.74rem; background:#e8e2d8; border-radius:6px; padding:.3rem .55rem; font-weight:600; }

/* Títulos de sección */
.titulo-sec .num { font-size:.82rem; font-weight:600; color:var(--coral) !important; }
.titulo-sec h2 { font-family:'Fraunces', serif !important; font-size:2.2rem; font-weight:600; line-height:1.1;
  letter-spacing:-.01em; margin:.3rem 0 .5rem 0; padding:0; }
.titulo-sec p { color:var(--gris) !important; font-size:1rem; margin:0 0 1.4rem 0; }

/* Pasos interactivos */
.st-key-pasos [data-testid="stButtonGroup"] button { background:#fff !important; border:1px solid var(--borde) !important; }
.st-key-pasos [data-testid="stButtonGroup"] button * { color:var(--tinta) !important; font-weight:600; }
.st-key-pasos [data-testid="stButtonGroup"] button[aria-checked="true"],
.st-key-pasos [data-testid="stButtonGroup"] button[kind*="Active"] { background:var(--tinta) !important; border-color:var(--tinta) !important; }
.st-key-pasos [data-testid="stButtonGroup"] button[aria-checked="true"] *,
.st-key-pasos [data-testid="stButtonGroup"] button[kind*="Active"] * { color:#fff !important; }
.recorrido { display:flex; align-items:center; margin:.4rem 0 1rem 0; }
.recorrido .p { width:12px; height:12px; border-radius:50%; background:#d8cfc2; flex:none; }
.recorrido .p.on { background:var(--coral); }
.recorrido .p.ya { background:var(--tinta); }
.recorrido .l { flex:1; height:2px; background:#d8cfc2; }
.recorrido .l.ya { background:var(--tinta); }
.salida { display:grid; grid-template-columns:1fr 1.5fr; gap:1.5rem; background:#fff; border:1px solid var(--borde-suave);
  border-radius:18px; padding:1.6rem; animation:aparecer .35s ease both; }
.salida .izq h3 { font-family:'Fraunces', serif !important; font-size:1.5rem; font-weight:600; margin:0 0 .4rem 0; padding:0; }
.salida .izq p { color:var(--gris) !important; font-size:.92rem; line-height:1.55; margin:0; }
.salida .izq .ej { margin-top:1rem; font-size:.76rem; color:#8a8176 !important; }
.salida .der { background:#faf7f2; border-radius:12px; padding:1.1rem 1.2rem; font-size:.9rem; line-height:1.55; }
.salida .der ul { margin:0; padding-left:1.1rem; } .salida .der li { margin-bottom:.35rem; }
.salida .der p { margin:0 0 .6rem 0; }
.sal-tit { font-size:.74rem; font-weight:700; color:var(--coral) !important; margin-bottom:.6rem; }
.cita { font-family:'Fraunces', serif; font-size:1.15rem; font-style:italic; }
.kw { display:inline-block; background:var(--salvia); border-radius:6px; padding:.3rem .6rem; margin:0 .3rem .4rem 0; font-size:.84rem; }
.nota { font-size:.82rem; color:var(--gris) !important; margin-top:.5rem !important; }
.anuncio { background:#fff; border:1px solid var(--borde-suave); border-radius:10px; overflow:hidden; }
.an-cab { display:flex; gap:.6rem; align-items:center; padding:.7rem .8rem .3rem .8rem; font-size:.82rem; line-height:1.2; }
.an-cab small { color:var(--gris) !important; }
.logo { width:30px; height:30px; border-radius:50%; background:var(--tinta); color:#fff !important; display:flex; align-items:center; justify-content:center; font-size:.7rem; font-weight:700; }
.anuncio p { padding:0 .8rem; font-size:.85rem; }
.an-pie { display:flex; justify-content:space-between; align-items:center; background:#f3eee6; padding:.6rem .8rem; }
.an-pie span { background:#e2dacd; border-radius:6px; padding:.25rem .55rem; font-size:.76rem; font-weight:600; }

/* Formulario */
.st-key-tarjeta { background:#fff; border-radius:20px; padding:1.8rem; box-shadow:0 20px 40px -24px rgba(21,18,15,.35); gap:.9rem; }
[data-testid="stWidgetLabel"] p { font-weight:600 !important; font-size:.88rem !important; color:var(--tinta) !important; }
.stTextInput [data-testid="stTextInputRootElement"], .stTextInput [data-baseweb="input"] { background:#faf7f2 !important; border:1px solid var(--borde) !important; border-radius:10px !important; transition:border-color .15s, box-shadow .15s; }
.stTextInput [data-testid="stTextInputRootElement"]:focus-within, .stTextInput [data-baseweb="input"]:focus-within { border-color:var(--coral) !important; box-shadow:0 0 0 3px rgba(226,88,62,.15) !important; }
.stTextInput [data-testid="stTextInputRootElement"] > div, .stTextInput [data-baseweb="base-input"], .stTextInput input { background:transparent !important; border:none !important; }
.stTextInput input { color:var(--tinta) !important; -webkit-text-fill-color:var(--tinta) !important; padding:.7rem .9rem !important; }
.stTextInput input::placeholder { color:#9b9285 !important; -webkit-text-fill-color:#9b9285 !important; }
.cupo { font-size:.86rem; color:var(--gris) !important; } .cupo b { color:var(--tinta) !important; }
label:has(input[role="switch"]) > div:first-of-type { background:#d8cfc2 !important; }
label:has(input[role="switch"]:checked) > div:first-of-type { background:var(--coral) !important; }
label:has(input[role="switch"]) > div:first-of-type > div { background:#fff !important; }

[data-testid="stButtonGroup"] > div { flex-wrap:wrap !important; overflow:visible !important; }
/* Botones */
button[kind="primary"], [data-testid="stBaseButton-primary"] { background:var(--coral) !important; border:none !important; border-radius:12px !important; font-weight:600 !important; padding:.75rem 1.2rem !important; transition:transform .15s ease, background .2s ease; }
button[kind="primary"] *, [data-testid="stBaseButton-primary"] * { color:#fff !important; }
button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover { background:#c9442c !important; transform:translateY(-2px); }
button[kind="secondary"], [data-testid="stBaseButton-secondary"] { background:#fff !important; border:1px solid var(--borde) !important; border-radius:12px !important; }
button[kind="secondary"] *, [data-testid="stBaseButton-secondary"] * { color:var(--tinta) !important; font-weight:500; }
button[kind="secondary"]:hover, [data-testid="stBaseButton-secondary"]:hover { border-color:var(--coral) !important; }
.st-key-tarjeta button[data-variant="pills"] { background:#faf7f2 !important; border:1px solid var(--borde) !important; }
.st-key-tarjeta button[data-variant="pills"] * { color:var(--tinta) !important; }
.st-key-tarjeta button[data-variant="pills"]:hover { border-color:var(--coral) !important; }
.st-key-tarjeta button[data-variant="pills"][aria-checked="true"] { background:var(--tinta) !important; border-color:var(--tinta) !important; }
.st-key-tarjeta button[data-variant="pills"][aria-checked="true"] * { color:#fff !important; }

/* Progreso */
@property --seg { syntax:'<integer>'; inherits:false; initial-value:0; }
.progreso { background:#fff; border:1px solid var(--borde-suave); border-radius:16px; padding:1.1rem 1.3rem; margin-top:1rem; }
.prog-cab { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:.3rem; margin-bottom:.5rem; }
.prog-fase { font-weight:700; font-size:.92rem; }
.prog-tiempo, .prog-tiempo * { font-size:.82rem; font-weight:600; color:var(--coral) !important; }
/* Reloj que cuenta los segundos solo, sin esperar a que termine un agente */
.reloj { counter-reset:seg var(--seg); animation:reloj 3600s linear both; }
.reloj::after { content:counter(seg); }
@keyframes reloj { from { --seg:var(--s0); } to { --seg:calc(var(--s0) + 3600); } }
/* Barra que avanza despacio dentro de la fase y brillo que recorre la barra */
.prog-pista { width:100%; height:10px; background:#efe8dd; border-radius:999px; overflow:hidden; margin-bottom:.6rem; }
.prog-relleno { height:100%; width:var(--hasta); border-radius:999px;
  background:var(--coral) linear-gradient(90deg, transparent, rgba(255,255,255,.45), transparent) no-repeat;
  background-size:40% 100%; animation:avance 150s cubic-bezier(.15,.7,.35,1) both, brillo 1.6s linear infinite; }
@keyframes avance { from { width:var(--desde); } to { width:var(--hasta); } }
@keyframes brillo { from { background-position:-60% 0; } to { background-position:160% 0; } }
/* Mensajes que se van turnando cada 5 segundos, con puntos suspensivos animados */
.prog-detalle { display:grid; font-size:.83rem; }
.prog-detalle > span { grid-area:1 / 1; color:var(--gris) !important; }
.msg-rota { opacity:0; animation:rotar 15s infinite; }
.msg-rota.m1 { animation-delay:-10s; } .msg-rota.m2 { animation-delay:-5s; }
@keyframes rotar { 0% { opacity:0; } 3%, 30% { opacity:1; } 33.3%, 100% { opacity:0; } }
.msg-rota::after, .msg-fijo::after { content:"..."; display:inline-block; width:1.2em; text-align:left; animation:puntos 1.2s steps(1) infinite; }
@keyframes puntos { 0% { content:""; } 25% { content:"."; } 50% { content:".."; } 75% { content:"..."; } }
/* Aviso que aparece solo si tarda más de lo normal */
.prog-aviso { font-size:.8rem; background:var(--coral-claro); border-radius:8px; opacity:0; max-height:0; overflow:hidden;
  margin-top:0; padding:0 .7rem; animation:aviso .5s ease var(--espera-aviso) forwards; }
@keyframes aviso { to { opacity:1; max-height:6em; margin-top:.7rem; padding:.5rem .7rem; } }
.fases { display:grid; grid-template-columns:repeat(auto-fit, minmax(140px, 1fr)); gap:.7rem; margin:1rem 0; }
.fase { border-radius:14px; padding:1rem; border:1px solid var(--borde-suave); background:#fff; transition:all .3s ease; }
.fase .marca { width:2rem; height:2rem; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:.8rem; font-weight:700; background:#efe8dd; color:var(--gris) !important; }
.fase .ftit { font-weight:700; font-size:.92rem; margin-top:.6rem; }
.fase .ftxt { font-size:.8rem; color:var(--gris) !important; line-height:1.4; margin-top:.2rem; }
.fase.hecha .marca { background:var(--tinta); color:#fff !important; }
.fase.activa { border-color:var(--coral); box-shadow:0 10px 24px -14px rgba(226,88,62,.6); }
.fase.activa .marca { background:var(--coral); color:#fff !important; animation:latido 1.6s infinite; }
.fase.pendiente { opacity:.55; }

/* Resultado */
.resumen-res { display:flex; flex-wrap:wrap; gap:.6rem; margin:.4rem 0 1.4rem 0; }
.chip { background:#fff; border-radius:999px; padding:.45rem .95rem; font-size:.84rem; font-weight:500; border:1px solid #cfdccb; }
[data-baseweb="tab-list"] { gap:.3rem; flex-wrap:wrap; }
[data-baseweb="tab"] { background:#fff !important; border-radius:10px 10px 0 0; padding:.5rem .9rem !important; }
[data-baseweb="tab"] p { font-size:.86rem !important; font-weight:500; color:var(--tinta) !important; }
[data-baseweb="tab-highlight"] { background:var(--coral) !important; }
[data-testid="stExpander"] details { background:#fff !important; border:1px solid var(--borde-suave) !important; border-radius:14px !important; }
[data-testid="stExpander"] summary p { color:var(--tinta) !important; font-weight:600; }
[data-testid="stAlert"] p { color:var(--tinta) !important; }

/* Sobre mí */
.foto { width:88px; height:88px; border-radius:50%; object-fit:cover; filter:sepia(.25) saturate(.9); border:3px solid #2c2722; margin-bottom:1.1rem; }
.st-key-sobre h2, .st-key-sobre h2 span { color:#fbf7f0 !important; }
.st-key-sobre h2 { font-family:'Fraunces', serif !important; font-size:2.3rem; font-weight:600; line-height:1.08; margin:0 0 1rem 0; padding:0; }
.st-key-sobre h2 em, .st-key-sobre h2 em * { color:var(--coral) !important; font-weight:400; }
.st-key-sobre .bio { color:#cfc6b8 !important; line-height:1.65; font-size:1rem; margin:0; }
.pie { margin-top:3rem; padding-top:1.4rem; border-top:1px solid #2c2722; display:flex; justify-content:space-between; font-size:.78rem; }
.pie span { color:#8d8477 !important; }

/* Adaptación móvil: elimina relleno visual y acerca el formulario arriba */
@media (max-width: 760px) {
  .st-key-hero { padding:2.2rem 0 2.4rem 0; }
  .st-key-hero h1 { font-size:2.15rem; margin-bottom:.8rem; }
  .st-key-hero .lead { font-size:.96rem; margin-bottom:1.1rem; }
  .preview { display:none !important; }
  .st-key-pasos { padding:1.6rem 0 1.6rem 0; }
  .st-key-analiza, .st-key-resultado, .st-key-sobre { padding:2.4rem 0 2.4rem 0; }
  .titulo-sec h2 { font-size:1.75rem; }
  .titulo-sec p { font-size:.92rem; margin-bottom:1rem; }
  .st-key-tarjeta { padding:1.25rem; border-radius:16px; }
  .salida { grid-template-columns:1fr; padding:1.1rem; gap:1rem; }
  .fases { grid-template-columns:repeat(2, 1fr); gap:.5rem; }
  .fase { padding:.75rem; }
  .pie { flex-direction:column; gap:.3rem; }
}
</style>
""",
    unsafe_allow_html=True,
)

if st.session_state.aviso:
    st.toast(st.session_state.aviso)
    st.session_state.aviso = None

# ------------------------------------------------------------------
# 1. Hero: mensaje a la izquierda, producto a la derecha (oculto en móvil)
# ------------------------------------------------------------------
with st.container(key="hero"):
    izq, der = st.columns([1.1, 1], gap="large", vertical_alignment="center")
    with izq:
        st.markdown(
            f"""
<div class="kicker">Un proyecto de {AUTOR}</div>
<h1>Mete una web.<br>Sal con una <em>propuesta de marketing</em>.</h1>
<div class="lead">Analizo cualquier empresa o negocio con web pública y en unos dos minutos te devuelvo su
auditoría de conversión, análisis competitivo, estrategia, SEO, anuncios de Meta, posts de Instagram y email de bienvenida.</div>
""",
            unsafe_allow_html=True,
        )
        st.button("Analizar un negocio →", type="primary", on_click=ir_al_formulario, use_container_width=True)
        st.markdown('<div class="mini">O empieza por un sector:</div>', unsafe_allow_html=True)
        st.pills(
            "Sector", SECTORES[:6], key="pill_hero",
            on_change=sector_desde_portada, label_visibility="collapsed",
        )
    with der:
        st.markdown(
            """
<div class="preview">
<div class="pv-barra"><span>propuesta_clinica_dental.pdf</span><span class="etq">Ejemplo ilustrativo</span></div>
<div class="pv-cuerpo">
<div class="pv-sec">1 · Resumen ejecutivo</div>
<p>Clínica familiar con buena oferta de tratamientos, pero su web no enseña reseñas ni facilita pedir cita desde el móvil.</p>
<div class="pv-sec">5 · SEO local</div>
<div class="pv-kws"><span>dentista urgencias madrid</span><span>ortodoncia invisible precio</span><span>dentista infantil</span></div>
<div class="pv-sec">6 · Meta Ads</div>
<div class="pv-ad"><div class="img"></div><div class="pv-pie"><b>Sonríe sin miedo al dentista</b><span>Pedir cita</span></div></div>
</div></div>
""",
            unsafe_allow_html=True,
        )

# ------------------------------------------------------------------
# 2. Formulario primero (acceso inmediato sin scroll excesivo en móvil)
# ------------------------------------------------------------------
@st.fragment
def seccion_formulario():
    tecleando = st.session_state.tecleo is not None
    if tecleando:
        quedan = st.session_state.tecleo
        for campo in CAMPOS_EJEMPLO:
            texto = EJEMPLO[campo]
            st.session_state[campo] = texto[:max(0, quedan)]
            quedan -= len(texto)
        if st.session_state.tecleo >= sum(len(EJEMPLO[c]) for c in CAMPOS_EJEMPLO):
            st.session_state.tecleo = None
            tecleando = False

    restantes = max(0, LIMITE_DIARIO - obtener_usos_hoy())

    st.markdown(
        """
<div class="titulo-sec"><div class="num">Pruébalo</div><h2>¿Qué negocio analizamos?</h2>
<p>Tu empresa, un comercio local o tu competidor directo. Solo necesita tener una web pública.</p></div>
""",
        unsafe_allow_html=True,
    )

    with st.container(key="tarjeta"):
        c_info, c_ej = st.columns([3, 2], vertical_alignment="center")
        with c_info:
            st.markdown(
                f'<div class="cupo">Quedan <b>{restantes} de {LIMITE_DIARIO}</b> demos gratuitas hoy</div>',
                unsafe_allow_html=True,
            )
        with c_ej:
            st.button("Probar con un ejemplo", on_click=cargar_ejemplo, use_container_width=True)

        c1, c2 = st.columns(2)
        with c1:
            st.text_input("Nombre del negocio", placeholder="Restaurante La Tagliatella", key="negocio")
        with c2:
            st.text_input("Web", placeholder="tunegocio.es", key="web")

        st.text_input("Sector", placeholder="Escríbelo o elige uno", key="sector")
        st.pills(
            "Sectores frecuentes", SECTORES, key="pill_sector",
            on_change=elegir_sector, label_visibility="collapsed",
        )
        st.text_input("Ciudad o zona", placeholder="Madrid", key="ciudad")

        st.toggle("Compararlo con un competidor", key="comparar")
        if st.session_state.comparar:
            st.text_input("Web del competidor", placeholder="competidor.es", key="web_competencia")

        generar = st.button(
            "Generar propuesta", type="primary", use_container_width=True, disabled=tecleando,
        )

    zona_progreso = st.empty()

    if tecleando:
        time.sleep(0.02)
        st.session_state.tecleo += 3
        st.rerun(scope="fragment")

    if generar:
        negocio = st.session_state.negocio.strip()
        web = normalizar_url(st.session_state.web)
        sector = st.session_state.sector.strip()
        ciudad = st.session_state.ciudad.strip()
        competidor = normalizar_url(st.session_state.web_competencia) if st.session_state.comparar else ""

        if restantes <= 0:
            st.error("Se han agotado las demos de hoy (el límite protege la API). Vuelve mañana.")
        elif not all([negocio, web, sector, ciudad]):
            st.warning("Falta algún dato: nombre, web, sector y ciudad son necesarios.")
        else:
            zona_progreso.markdown(html_fases(0, "Descargando y limpiando el contenido de la web..."), unsafe_allow_html=True)
            contenido_web = leer_web_limpia(web)
            contenido_competencia = leer_web_limpia(competidor) if competidor else "No se ha proporcionado web de competidor."
            info_competencia = (
                f"Compara con el competidor {competidor}."
                if competidor
                else "No se ha proporcionado web de competidor; evalúa el posicionamiento frente al estándar del sector."
            )
            inicio = time.time()
            try:
                resultado = ejecutar_agencia(
                    {
                        "negocio": negocio,
                        "web": web,
                        "contenido_web": contenido_web,
                        "info_competencia": info_competencia,
                        "contenido_competencia": contenido_competencia,
                        "sector": sector,
                        "ciudad": ciudad,
                        "archivo": "web_demo",
                    },
                    zona_progreso,
                )
            except Exception as e:
                zona_progreso.empty()
                detalle = str(e)
                if "503" in detalle or "UNAVAILABLE" in detalle or "high demand" in detalle:
                    st.warning("Los servidores de Gemini tienen un pico de tráfico ahora mismo (error 503). Espera unos 20 segundos y vuelve a intentarlo.")
                elif "429" in detalle or "RESOURCE_EXHAUSTED" in detalle:
                    st.warning("Se ha alcanzado el límite de peticiones por minuto de la API gratuita. Espera 1 minuto y vuelve a intentarlo.")
                else:
                    st.error("No he podido conectar con el modelo. Revisa la URL o prueba en unos minutos.")
                with st.expander("Detalle técnico"):
                    st.code(detalle)
            else:
                sumar_uso_hoy()
                st.session_state.historial.insert(0, {
                    "negocio": negocio, "sector": sector, "ciudad": ciudad,
                    "competidor": bool(competidor), "texto": normalizar_markdown(resultado.raw),
                    "segundos": int(time.time() - inicio),
                })
                st.session_state.activa = 0
                st.session_state.aviso = f"Propuesta para {negocio} lista"
                st.rerun()


with st.container(key="analiza"):
    seccion_formulario()

# ------------------------------------------------------------------
# 3. Resultado
# ------------------------------------------------------------------
historial = st.session_state.historial
hay_ejemplo = os.path.exists(ARCHIVO_EJEMPLO)

if historial or hay_ejemplo:
    with st.container(key="resultado"):
        if historial:
            if len(historial) > 1:
                nombres = [f'{i + 1}. {h["negocio"]}' for i, h in enumerate(historial)]
                elegido = st.segmented_control(
                    "Tus análisis de esta sesión", nombres,
                    default=nombres[st.session_state.activa or 0], key=f"selector_{len(historial)}",
                )
                if elegido:
                    st.session_state.activa = nombres.index(elegido)

            p = historial[st.session_state.activa or 0]
            minutos, segundos = divmod(p["segundos"], 60)
            secciones = dividir_secciones(p["texto"])
            chips = [
                f'{p["sector"]} · {p["ciudad"]}',
                f"Generada en {minutos} min {segundos} s",
                f"{len(secciones)} secciones" if secciones else "Documento completo",
                "Con competidor" if p["competidor"] else "Sin competidor",
            ]
            st.markdown(
                f"""
<div class="titulo-sec"><div class="num">Resultado</div><h2>Propuesta para {p["negocio"]}</h2></div>
<div class="resumen-res">{"".join(f'<span class="chip">{c}</span>' for c in chips)}</div>
""",
                unsafe_allow_html=True,
            )
            mostrar_propuesta(p["texto"], p["negocio"], clave=f"descarga_{st.session_state.activa}",
                              sector=p["sector"], ciudad=p["ciudad"])
            st.button("Analizar otro negocio", on_click=limpiar_formulario, use_container_width=True)
        else:
            st.markdown(
                """
<div class="titulo-sec"><div class="num">Ejemplo real</div><h2>Así es una propuesta completa</h2>
<p>Generada con la herramienta, para que la veas sin esperar.</p></div>
""",
                unsafe_allow_html=True,
            )
            with open(ARCHIVO_EJEMPLO, "r", encoding="utf-8") as f:
                mostrar_propuesta(f.read(), EJEMPLO["negocio"], clave="descarga_ejemplo",
                                  sector=EJEMPLO["sector"], ciudad=EJEMPLO["ciudad"])

# ------------------------------------------------------------------
# 4. Cómo funciona (debajo del resultado para priorizar la acción)
# ------------------------------------------------------------------
DESCRIPCIONES = {
    "Análisis web": "Audita la web del negocio: qué vende, a quién, sus sedes reales y qué frena la conversión.",
    "Competencia": "Compara el negocio frente al sector o un rival directo: qué hace mejor, peor y cómo diferenciarse.",
    "Estrategia": "Define el perfil de cliente ideal, sus objeciones de compra y los ángulos de venta más rentables.",
    "SEO local": "Mapea las búsquedas transaccionales en Google y las acciones clave en Google Maps o e-commerce.",
    "Copy": "Redacta tres anuncios de respuesta directa en Meta, cinco posts de Instagram y un email de bienvenida.",
    "Revisión": "Audita todo: ortografía, titulares de máximo 40 caracteres y cero datos inventados.",
}


@st.fragment
def seccion_pasos():
    st.markdown(
        """
<div class="titulo-sec"><div class="num">Cómo funciona</div><h2>Seis especialistas, una propuesta</h2>
<p>Cada fase la ejecuta un agente especializado que entrega su análisis al siguiente. Pulsa en cada una para ver qué produce.</p></div>
""",
        unsafe_allow_html=True,
    )
    nombres = [f"{i + 1}. {t}" for i, (t, _) in enumerate(FASES)]
    elegido = st.segmented_control(
        "Fase", nombres, default=nombres[0], key="paso_sel", label_visibility="collapsed",
    ) or nombres[0]
    idx = nombres.index(elegido)
    fase = FASES[idx][0]

    puntos = []
    for i in range(len(FASES)):
        clase = "on" if i == idx else ("ya" if i < idx else "")
        puntos.append(f'<div class="p {clase}"></div>')
        if i < len(FASES) - 1:
            puntos.append(f'<div class="l {"ya" if i < idx else ""}"></div>')

    st.markdown(
        f"""
<div class="recorrido">{"".join(puntos)}</div>
<div class="salida" key="{idx}">
<div class="izq"><h3>{fase}</h3><p>{DESCRIPCIONES[fase]}</p>
<div class="ej">Ejemplo ilustrativo para una clínica dental en Madrid.</div></div>
<div class="der">{SALIDAS_PASOS[fase]}</div>
</div>
""",
        unsafe_allow_html=True,
    )


with st.container(key="pasos"):
    seccion_pasos()

# ------------------------------------------------------------------
# 5. Sobre mí
# ------------------------------------------------------------------
boton_github = f'<a class="sec" href="{GITHUB}" target="_blank">Ver el código en GitHub →</a>' if GITHUB else ""
contacto_html = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@500;600&display=swap');
body {{ margin:0; font-family:'Inter', sans-serif; background:transparent; }}
.c {{ display:flex; flex-direction:column; gap:.7rem; }}
a, button {{ all:unset; box-sizing:border-box; cursor:pointer; display:flex; justify-content:space-between; align-items:center;
  width:100%; padding:1rem 1.2rem; border-radius:12px; font-weight:600; font-size:15px; font-family:'Inter', sans-serif;
  transition:transform .15s ease, background .2s ease, border-color .2s ease; }}
a:hover, button:hover {{ transform:translateX(4px); }}
.pri {{ background:#e2583e; color:#fff; }} .pri:hover {{ background:#c9442c; }}
.sec {{ border:1px solid #3a342e; color:#fbf7f0; }} .sec:hover {{ border-color:#e2583e; }}
.sec small {{ color:#8d8477; font-weight:500; font-size:13px; }}
.ok {{ border-color:#7fae7a !important; }} .ok small {{ color:#a9d3a4 !important; }}
</style>
<div class="c">
<a class="pri" href="{LINKEDIN}" target="_blank" rel="noopener">Hablemos en LinkedIn <span>→</span></a>
<button class="sec" id="copiar"><span>{EMAIL}</span><small id="estado">Copiar email</small></button>
{boton_github}
</div>
<script>
const b = document.getElementById('copiar'), e = document.getElementById('estado');
b.addEventListener('click', async () => {{
  let ok = false;
  try {{ await navigator.clipboard.writeText('{EMAIL}'); ok = true; }} catch (err) {{}}
  if (!ok) {{
    const t = document.createElement('textarea'); t.value = '{EMAIL}'; document.body.appendChild(t);
    t.select(); try {{ ok = document.execCommand('copy'); }} catch (err) {{}} t.remove();
  }}
  e.textContent = ok ? '¡Copiado!' : 'Selecciónalo y cópialo';
  b.classList.toggle('ok', ok);
  setTimeout(() => {{ e.textContent = 'Copiar email'; b.classList.remove('ok'); }}, 2000);
}});
</script>
"""

with st.container(key="sobre"):
    izq, der = st.columns([1.4, 1], gap="large", vertical_alignment="center")
    with izq:
        st.markdown(
            f"""
{foto_html()}
<div class="kicker">Quién está detrás</div>
<h2>Hola, soy Ulises.<br><em>Marketing con mentalidad técnica.</em></h2>
<p class="bio">Estudio 2º de Marketing y Publicidad en Castellón. He creado esta herramienta para automatizar
la primera auditoría que haría a un negocio antes de proponerle una campaña: analizar su propuesta de valor,
compararlo frente a su competencia y estructurar su captación digital.</p>
""",
            unsafe_allow_html=True,
        )
    with der:
        components.html(contacto_html, height=200 if GITHUB else 135)
    st.markdown(
        f'<div class="pie"><span>© {date.today().year} {AUTOR}</span>'
        f"<span>Python · CrewAI · Gemini API · Streamlit</span></div>",
        unsafe_allow_html=True,
    )

# Desplazamiento suave hasta el formulario (botón de portada y sectores)
if st.session_state.desplazar:
    components.html(
        f"""<script>/* {st.session_state.desplazar} */
setTimeout(() => {{
  const d = window.parent.document.querySelector('.st-key-analiza');
  if (d) d.scrollIntoView({{ behavior: 'smooth', block: 'start' }});
}}, 150);
</script>""",
        height=0,
    )