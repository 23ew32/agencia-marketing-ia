# agencia.py — Agencia de marketing con 6 agentes de IA y auditoría competitiva
# Autor: Ulises Sánchez Salvador

import os
from datetime import datetime

from dotenv import load_dotenv
from crewai import Agent, Task, Crew, Process, LLM
from crewai_tools import ScrapeWebsiteTool

# 1) Cargar la clave de Gemini y el modelo (.env local o Secrets de Streamlit Cloud)
load_dotenv()

try:
    import streamlit as st
    for k, v in st.secrets.items():
        os.environ[k] = str(v)
except Exception:
    pass

MODELO_PRINCIPAL = os.getenv("MODELO", "gemini/gemini-3.5-flash-lite")
MODELO_RESPALDO = os.getenv("MODELO_RESPALDO", "gemini/gemini-2.5-flash")

llm = LLM(
    model=MODELO_PRINCIPAL,
    api_key=os.getenv("GEMINI_API_KEY"),
    temperature=0.1,
    num_retries=3,
    fallbacks=[{"model": MODELO_RESPALDO, "api_key": os.getenv("GEMINI_API_KEY")}],
)

# 2) Herramienta para leer webs
lector_web = ScrapeWebsiteTool()

# 3) Los 6 agentes
analista = Agent(
    role="Analista de negocio y auditor CRO",
    goal="Auditar la web principal de {negocio} ({web}), detectar su oferta real, sedes verificadas y cuellos de botella de conversión",
    backstory=(
        "Eres un consultor senior de CRO (Conversion Rate Optimization) y auditoría digital en España. "
        "Analizas webs buscando qué vende exactamente, cómo captura leads o ventas, qué prueba social muestra "
        "y qué fricciones frenan al usuario. Solo afirmas lo que aparece en la web; si un dato no figura "
        "o la web bloquea el acceso, lo indicas sin inventar nada."
    ),
    tools=[lector_web],
    llm=llm,
    verbose=True,
)

competencia = Agent(
    role="Analista de inteligencia competitiva y benchmarking",
    goal="Comparar a {negocio} frente a su competencia ({info_competencia}) en propuesta de valor, confianza, UX y oferta comercial",
    backstory=(
        "Eres especialista en benchmarking estratégico. No das consejos genéricos: comparas "
        "cómo posiciona cada marca su oferta, qué garantías o prueba social enseña, qué fricciones tiene "
        "su proceso de compra/reserva y dónde hay huecos reales para ganar cuota de mercado."
    ),
    tools=[lector_web],
    llm=llm,
    verbose=True,
)

estratega = Agent(
    role="Estratega de marketing y posicionamiento",
    goal="Definir segmento rentable, objeciones reales de compra, propuesta de valor y 3 ángulos de venta para {negocio}",
    backstory=(
        "Diseñas estrategias orientadas a retorno y conversión para empresas en España. "
        "Aterrizas cada ángulo en dolores reales del cliente, objeciones que frenan la compra "
        "y mecanismos concretos por los que {negocio} es mejor opción."
    ),
    llm=llm,
    verbose=True,
)

seo_local = Agent(
    role="Especialista en SEO local, transaccional y Google Business Profile",
    goal="Diseñar la estrategia de captación orgánica en Google Search y Google Maps para {negocio}",
    backstory=(
        "Eres experto en SEO en España. Distingues con rigor entre negocios con sedes físicas "
        "(donde priorizas Google Business Profile, categorías, reseñas geolocalizadas y landings locales) "
        "y e-commerce puros sin tienda física (donde priorizas SEO transaccional, arquitectura de categorías y Google Merchant)."
    ),
    llm=llm,
    verbose=True,
)

copywriter = Agent(
    role="Copywriter de respuesta directa y contenidos",
    goal="Redactar anuncios de Meta Ads de alta conversión, guiones/copys de Instagram y email de bienvenida para {negocio}",
    backstory=(
        "Escribes en español de España natural, persuasivo y orientado a la acción, usando estructuras "
        "probadas (gancho de interrupción de scroll, problema/deseo, mecanismo/prueba y CTA). "
        "Nunca inventas precios, descuentos ni garantías que no existan en la web del negocio."
    ),
    llm=llm,
    verbose=True,
)

director = Agent(
    role="Director de cuentas y editor jefe",
    goal="Auditar la propuesta completa de {negocio} manteniendo todo el detalle técnico y garantizando un Markdown impecable",
    backstory=(
        "Eres el filtro final de calidad de la agencia. Corriges ortografía en español de España, "
        "verificas que ningún titular de Meta Ads supere los 40 caracteres, eliminas hashtags con espacios "
        "o datos no verificados, y conservas toda la profundidad accionable del equipo sin resumir en exceso."
    ),
    llm=llm,
    verbose=True,
)

# 4) Las 6 tareas en cadena
tarea_analisis = Task(
    description=(
        "Lee la web principal {web} usando tu herramienta. El usuario indica que el negocio es {negocio}, "
        "sector {sector}, en {ciudad}.\n"
        "IMPORTANTE: Contrasta las ubicaciones o sedes que indique el usuario con lo que realmente aparece en la web "
        "(si en la web figuran otras ciudades o sedes físicas, usa los datos reales de la web y aclara la diferencia; "
        "si es un e-commerce sin tienda física, indícalo explícitamente).\n"
        "Entrega un informe estructurado con:\n"
        "1) Oferta y público: qué productos/servicios concretos vende, posicionamiento percibido y a quién se dirige.\n"
        "2) Sedes y canales de conversión: ubicaciones reales verificadas y cómo compra o pide cita el usuario.\n"
        "3) Auditoría CRO (3 puntos fuertes y 3 fricciones críticas): evalúa visibilidad de prueba social (reseñas, cifras, casos), "
        "claridad de la propuesta de valor en portada y obstáculos que hacen perder clientes."
    ),
    expected_output="Informe de auditoría de negocio y conversión con datos verificados de la web.",
    agent=analista,
)

tarea_competencia = Task(
    description=(
        "Basándote en el análisis previo de {negocio} (sector {sector}) y en esta instrucción: {info_competencia}. "
        "Si se facilita una URL de competidor, léela con tu herramienta. Si no se facilita URL, evalúa el estándar "
        "habitual de los competidores directos del sector {sector} en el ámbito real del negocio (sin inventar nombres ni precios).\n"
        "Estructura tu informe obligatoriamente en estos 3 bloques con argumentos concretos:\n"
        "1) Qué hace MEJOR {negocio} frente a la competencia (en oferta, confianza, UX o condiciones comerciales).\n"
        "2) Qué hace PEOR o en qué va por detrás respecto a la competencia.\n"
        "3) 3 vías concretas y accionables de DIFERENCIACIÓN (qué implementar exactamente en web, oferta o servicio)."
    ),
    expected_output="Benchmarking competitivo detallado en 3 bloques con acciones concretas.",
    agent=competencia,
    context=[tarea_analisis],
)

tarea_estrategia = Task(
    description=(
        "Con la auditoría CRO y el análisis de competencia (respetando las ubicaciones verificadas), define para {negocio}:\n"
        "1) Cliente ideal (Buyer Persona): perfil demográfico realista, situación de compra, 2 dolores principales, "
        "2 objeciones reales que frenan su compra y canales donde busca información.\n"
        "2) Propuesta de valor diferencial: una frase clara y potente apoyada en sus ventajas verificadas.\n"
        "3) 3 ángulos de comunicación distintos: para cada ángulo indica el enfoque psicológico, qué objeción resuelve "
        "y qué argumento de prueba de la web utiliza."
    ),
    expected_output="Buyer persona con objeciones, propuesta de valor y 3 ángulos estratégicos desarrollados.",
    agent=estratega,
    context=[tarea_analisis, tarea_competencia],
)

tarea_seo = Task(
    description=(
        "Para {negocio} (en las ciudades reales donde opera según el análisis), diseña un plan de captación orgánica:\n"
        "1) 5 palabras clave transaccionales o de alta intención comercial que buscaría un cliente listo para comprar/reservar en Google.\n"
        "2) 4 acciones tácticas de posicionamiento:\n"
        "   - Si tiene tiendas/clínicas físicas: optimización de Google Business Profile (categorías, reseñas con keywords, Google Posts, Q&A) y landings locales.\n"
        "   - Si es un e-commerce puro sin tienda física: arquitectura SEO de categorías transaccionales, optimización de fichas/Google Merchant Center y captación de búsquedas de marca/producto (sin inventar locales en Google Maps)."
    ),
    expected_output="5 keywords transaccionales y 4 acciones tácticas de SEO/Google Business Profile.",
    agent=seo_local,
    context=[tarea_analisis, tarea_competencia, tarea_estrategia],
)

tarea_textos = Task(
    description=(
        "Con la estrategia y ventajas diferenciales detectadas, redacta piezas listas para lanzar para {negocio}:\n"
        "1) 3 anuncios de Meta Ads (uno por ángulo). Para cada anuncio incluye:\n"
        "   - Público objetivo y formato creativo recomendado (ej. vídeo UGC, carrusel, imagen estática).\n"
        "   - Texto principal completo (con primera línea gancho para frenar el scroll + desarrollo persuasivo + prueba real).\n"
        "   - Titular de MÁXIMO 40 caracteres.\n"
        "   - Llamada a la acción (CTA).\n"
        "2) 5 publicaciones de Instagram: para cada una indica Formato (Reel, Carrusel o Post estático), Idea visual, "
        "Copy literal completo listo para copiar y publicar (con gancho inicial y llamada a la acción) y máximo 5 hashtags "
        "en minúsculas o CamelCase SIN espacios dentro de cada etiqueta.\n"
        "3) 1 email de bienvenida completo para leads/suscriptores nuevos (Asunto atractivo + Cuerpo estructurado + CTA claro)."
    ),
    expected_output="3 anuncios completos de Meta Ads, 5 publicaciones detalladas de Instagram y 1 email de bienvenida.",
    agent=copywriter,
    context=[tarea_competencia, tarea_estrategia],
)

tarea_revision = Task(
    description=(
        "Audita y consolida todo el trabajo de los especialistas anteriores para {negocio}. "
        "REGLAS DE EDICIÓN:\n"
        "- NO resumas ni recorte los detalles específicos, copys, formatos creativos ni acciones tácticas que han creado los especialistas.\n"
        "- Corrige cualquier falta de ortografía en español de España (incluidas tildes en imperativos como 'equípate', 'descúbrelo').\n"
        "- Verifica estrictamente que cada titular de Meta Ads tenga 40 caracteres o menos.\n"
        "- Verifica que ningún hashtag tenga espacios internos (ej. usa #VidaRural, nunca #Vida Rural).\n"
        "- Elimina cualquier dato inventado o ciudad no verificada en la web.\n"
        "- NO incluyas saludos ni comentarios tuyos al principio ('Como Director de cuentas...'); empieza directamente con '## 1. Resumen ejecutivo'.\n\n"
        "FORMATO OBLIGATORIO DE SALIDA:\n"
        "- Cada una de las 9 secciones DEBE empezar en una línea nueva con '## ' seguido del número y título exacto.\n"
        "- Deja una línea en blanco debajo de cada título '## '.\n"
        "- Usa viñetas ('- **Etiqueta:** texto') en líneas separadas para cada punto.\n\n"
        "## 1. Resumen ejecutivo\n"
        "## 2. Auditoría de la web actual\n"
        "## 3. Análisis de competencia (Mejor, Peor y Diferenciación)\n"
        "## 4. Estrategia diferencial\n"
        "## 5. SEO Local y Google Maps\n"
        "## 6. Campaña Meta Ads\n"
        "## 7. Plan de contenidos Instagram\n"
        "## 8. Email de bienvenida\n"
        "## 9. Próximos pasos"
    ),
    expected_output="Propuesta comercial completa y detallada en Markdown con encabezados '## ' y sin texto introductorio previo.",
    agent=director,
    context=[tarea_analisis, tarea_competencia, tarea_estrategia, tarea_seo, tarea_textos],
    output_file="propuestas/propuesta_{archivo}.md",
)

# 5) Equipo
agencia = Crew(
    agents=[analista, competencia, estratega, seo_local, copywriter, director],
    tasks=[tarea_analisis, tarea_competencia, tarea_estrategia, tarea_seo, tarea_textos, tarea_revision],
    process=Process.sequential,
    max_rpm=3,
    verbose=True,
)

# 6) Ejecución por consola
if __name__ == "__main__":
    print("\n=== AGENCIA DE MARKETING CON IA (6 AGENTES) ===\n")
    negocio = input("Nombre del negocio: ").strip()
    web = input("Web del negocio (con https://): ").strip()
    web_competencia = input("Web de un competidor (opcional, pulsa Enter para saltar): ").strip()
    sector = input("Sector (ej.: restaurante, clínica dental, gimnasio): ").strip()
    ciudad = input("Ciudad: ").strip()

    if web_competencia:
        info_competencia = f"Analiza también y compara con la web del competidor: {web_competencia}"
    else:
        info_competencia = "No se ha proporcionado web de competidor; evalúa el posicionamiento frente al estándar del sector."

    nombre_limpio = "".join(c if c.isalnum() else "_" for c in negocio.lower())
    archivo = nombre_limpio + "_" + datetime.now().strftime("%Y%m%d_%H%M")

    resultado = agencia.kickoff(inputs={
        "negocio": negocio,
        "web": web,
        "info_competencia": info_competencia,
        "sector": sector,
        "ciudad": ciudad,
        "archivo": archivo,
    })

    print("\n\n✅ Propuesta terminada. La tienes en la carpeta 'propuestas'.\n")