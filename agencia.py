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

llm = LLM(
    model=os.getenv("MODELO", "gemini/gemini-3.5-flash-lite"),
    api_key=os.getenv("GEMINI_API_KEY"),
    temperature=0.1,
)

# 2) Herramienta para leer webs
lector_web = ScrapeWebsiteTool()

# 3) Los 6 agentes
analista = Agent(
    role="Analista de negocio y auditor web",
    goal="Analizar la web principal de {negocio} ({web}), detectar qué vende, sus sedes reales y sus puntos fuertes y débiles",
    backstory=(
        "Llevas años auditando webs de pymes y negocios locales en España. "
        "Solo afirmas lo que ves en la web que lees; si un dato no aparece o la web bloquea el acceso, "
        "lo indicas claramente sin inventar nada."
    ),
    tools=[lector_web],
    llm=llm,
    verbose=True,
)

competencia = Agent(
    role="Analista de inteligencia competitiva y benchmarking",
    goal="Comparar a {negocio} frente a su competencia ({info_competencia}) para detectar qué hace mejor, peor y dónde diferenciarse",
    backstory=(
        "Eres un consultor especializado en benchmarking comercial. Analizas propuestas de valor, "
        "claridad de oferta, confianza y experiencia de usuario de los competidores para encontrar "
        "huecos de mercado donde el cliente pueda ganar cuota."
    ),
    tools=[lector_web],
    llm=llm,
    verbose=True,
)

estratega = Agent(
    role="Estratega de marketing digital",
    goal="Definir cliente ideal, propuesta de valor diferencial y ángulos de venta para {negocio}",
    backstory=(
        "Diseñas estrategias para negocios locales con presupuestos reales. "
        "Transformas las brechas frente a la competencia en ángulos de venta rentables."
    ),
    llm=llm,
    verbose=True,
)

seo_local = Agent(
    role="Especialista en SEO local y Google Business Profile",
    goal="Detectar oportunidades de búsqueda local y optimizar Google Maps o SEO transaccional para {negocio}",
    backstory=(
        "Eres experto en posicionamiento en España. Sabes distinguir perfectamente entre negocios "
        "con local físico (que necesitan Google Maps) y e-commerce puros (que necesitan SEO transaccional)."
    ),
    llm=llm,
    verbose=True,
)

copywriter = Agent(
    role="Copywriter de anuncios y redes sociales",
    goal="Escribir anuncios y publicaciones persuasivas listas para publicar para {negocio}",
    backstory=(
        "Escribes en español de España, directo y sin relleno. Nunca inventas precios, "
        "descuentos ni garantías que no aparezcan en la web del negocio."
    ),
    llm=llm,
    verbose=True,
)

director = Agent(
    role="Director de cuentas",
    goal="Auditar todo el trabajo, corregir ortografía, eliminar datos inventados y entregar una propuesta impecable en Markdown para {negocio}",
    backstory=(
        "Eres el filtro final de calidad. Revisas que los titulares no pasen de 40 caracteres, "
        "corriges faltas de ortografía en español de España, eliminas promesas falsas y aplicas siempre "
        "encabezados Markdown con '## ' y listas con viñetas limpias."
    ),
    llm=llm,
    verbose=True,
)

# 4) Las 6 tareas en cadena
tarea_analisis = Task(
    description=(
        "Lee la web principal {web} usando tu herramienta. El usuario indica que el negocio es {negocio}, "
        "sector {sector}, en {ciudad}. "
        "IMPORTANTE: Contrasta las ubicaciones o sedes que indique el usuario con lo que realmente aparece en la web "
        "(si en la web figuran otras ciudades o sedes físicas, usa los datos reales de la web y aclara la diferencia; "
        "si es un e-commerce sin tienda física, indícalo explícitamente). "
        "Entrega: 1) Qué vende {negocio} y a quién se dirige; 2) Sedes/ubicación real y cómo se contacta/compra; "
        "3) 3 puntos fuertes y 3 puntos débiles internos de su propia web."
    ),
    expected_output="Informe de auditoría de la web principal en viñetas claras.",
    agent=analista,
)

tarea_competencia = Task(
    description=(
        "Basándote en el análisis previo de {negocio} (sector {sector}) y en esta instrucción: {info_competencia}. "
        "Si se facilita una URL de competidor, léela con tu herramienta. Si no se facilita URL, evalúa el estándar "
        "habitual de los competidores directos del sector {sector} en las ciudades reales del negocio (sin inventar nombres de empresas ni precios). "
        "Estructura tu informe obligatoriamente en estos 3 bloques:\n"
        "1) Qué hace MEJOR {negocio} frente a la competencia.\n"
        "2) Qué hace PEOR o en qué va por detrás respecto a la competencia.\n"
        "3) 3 vías concretas de DIFERENCIACIÓN para destacar y captar clientes."
    ),
    expected_output="Lista estructurada con: qué hace mejor, qué hace peor y 3 vías de diferenciación.",
    agent=competencia,
    context=[tarea_analisis],
)

tarea_estrategia = Task(
    description=(
        "Con la auditoría web y el análisis de competencia (respetando las ubicaciones verificadas), define para {negocio}: "
        "1) Cliente ideal (edad, situación, dolor principal y canales); "
        "2) Propuesta de valor en una sola frase apoyada en sus ventajas competitivas; "
        "3) 3 ángulos de comunicación distintos."
    ),
    expected_output="Cliente ideal, propuesta de valor diferencial y 3 ángulos explicados en 2-3 líneas cada uno.",
    agent=estratega,
    context=[tarea_analisis, tarea_competencia],
)

tarea_seo = Task(
    description=(
        "Para {negocio} (en las ciudades reales donde opera según el análisis), propón: "
        "5 búsquedas reales de intención comercial que haría un cliente en Google y "
        "4 acciones concretas para mejorar su ficha de Google Business Profile (Google Maps) frente a sus rivales. "
        "Si el análisis confirma que es un e-commerce sin tienda física, enfoca las 4 acciones en SEO transaccional "
        "y Google Merchant/Shopping en lugar de inventar locales físicos en Google Maps."
    ),
    expected_output="5 palabras clave y 4 acciones concretas de posicionamiento.",
    agent=seo_local,
    context=[tarea_analisis, tarea_competencia, tarea_estrategia],
)

tarea_textos = Task(
    description=(
        "Con la estrategia y ventajas diferenciales detectadas, redacta para {negocio}: "
        "1) 3 anuncios de Meta Ads (uno por ángulo; cada uno con texto principal, titular de MÁXIMO 40 caracteres y llamada a la acción); "
        "2) 5 posts de Instagram escribiendo el copy literal completo listo para copiar y publicar (no un resumen de lo que trataría el post, y con hashtags sin espacios); "
        "3) 1 email de bienvenida completo para leads nuevos."
    ),
    expected_output="3 anuncios de Meta Ads, 5 publicaciones completas de Instagram y 1 email.",
    agent=copywriter,
    context=[tarea_competencia, tarea_estrategia],
)

tarea_revision = Task(
    description=(
        "Revisa todos los informes anteriores. Corrige cualquier falta de ortografía (incluidas tildes en imperativos como 'equípate'), "
        "verifica que los titulares de Meta Ads tengan 40 caracteres o menos, comprueba que ningún hashtag tenga espacios "
        "y elimina cualquier dato inventado o ciudad no verificada en la web.\n\n"
        "FORMATO OBLIGATORIO DE SALIDA:\n"
        "- Cada una de las 9 secciones DEBE empezar en una línea nueva con '## ' (dos almohadillas y un espacio) seguido del número y título exacto.\n"
        "- Deja siempre una línea en blanco debajo de cada título '## '.\n"
        "- Usa viñetas ('- **Etiqueta:** texto') en líneas separadas para cada punto, nunca bloques de texto apelotonados.\n\n"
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
    expected_output="Propuesta comercial completa en Markdown con encabezados '## ' y listas con viñetas en líneas separadas.",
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
    sector = input("Sector (ej.: fisioterapia, taller, academia): ").strip()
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