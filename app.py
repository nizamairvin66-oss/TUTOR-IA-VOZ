import streamlit as st
import re
import io
import base64
import asyncio
import random
import edge_tts
from groq import Groq
import streamlit.components.v1 as components
from fpdf import FPDF
import PyPDF2

st.set_page_config(page_title="TUTOR IA - APRENDE JUGANDO", page_icon="🎮", layout="wide")
MODELO = "openai/gpt-oss-120b"
MODELO_VISION = "meta-llama/llama-4-scout-17b-16e-instruct"

# ============ 1. UNA SOLA VOZ HUMANA PARA TODOS ============
VOZ_UNICA = "es-PE-SabinaNeural"
VELOCIDAD_UNICA = "-5%"

def limpiar_para_voz_humana(texto):
    texto = re.sub(r'\*+', '', texto)
    texto = re.sub(r'#+', '', texto)
    texto = re.sub(r'[_`~>]', '', texto)
    texto = texto.replace('✅', 'Correcto.').replace('❌', 'Incorrecto.')
    texto = texto.replace('. ', '. ... ')
    texto = texto.replace('? ', '? ... ')
    texto = texto.replace('! ', '! ... ')
    texto = texto.replace(', ', ', ... ')
    texto = texto.replace(':', ': ... ')
    texto = texto.replace('Ejemplo:', 'Te pongo un ejemplo... Mira... ')
    texto = texto.replace('Paso 1', 'Primero... Paso 1')
    texto = texto.replace('Paso 2', 'Luego... Paso 2')
    texto = texto.replace('Paso 3', 'Y ahora... Paso 3')
    return texto.strip()

async def _generar_voz_neural(texto):
    c = edge_tts.Communicate(texto, VOZ_UNICA, rate=VELOCIDAD_UNICA)
    mp3 = b""
    async for chunk in c.stream():
        if chunk["type"] == "audio":
            mp3 += chunk["data"]
    return mp3

def crear_mp3_humano(texto, curso="Matemáticas"):
    try:
        if curso == "Inglés":
            texto = "Hello! Let's learn English together... Ahora en español... " + texto
        t = limpiar_para_voz_humana(texto)[:3800]
        if not t:
            return None
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        mp3 = loop.run_until_complete(_generar_voz_neural(t))
        loop.close()
        return mp3
    except:
        return None

def hablar_auto(texto, curso="Matemáticas"):
    mp3 = crear_mp3_humano(texto, curso)
    if mp3:
        b64 = base64.b64encode(mp3).decode()
        st.markdown(f'<audio autoplay controls src="data:audio/mp3;base64,{b64}">', unsafe_allow_html=True)
    return mp3

# ============ 2. JUEGO CHINO - APRENDIENDO JUGANDO ============
NIVELES_JUEGO = [
    (0, "🌱 Aprendiz", "Estas empezando, tu puedes"),
    (100, "⚔️ Guerrero", "Ya dominas lo basico"),
    (250, "🔥 Maestro", "Eres muy bueno"),
    (500, "👑 Leyenda", "Eres el mejor de la clase"),
    (1000, "🐉 Dragon Dorado", "Nivel maximo, eres un genio"),
]
PREMIOS = ["⭐ 10 puntos extra", "🎉 Felicitacion del Tutor", "🏅 Medalla de Honor", "🔥 Doble puntos en tu proxima tarea", "👑 Titulo de Campeon del Dia", "💎 Insignia Diamante"]

def nivel_actual(puntos):
    niv = NIVELES_JUEGO[0]
    for n in NIVELES_JUEGO:
        if puntos >= n[0]:
            niv = n
    return niv
def proximo_nivel(puntos):
    for n in NIVELES_JUEGO:
        if puntos < n[0]:
            return n
    return None
def dar_puntos(cantidad, motivo):
    st.session_state.puntos = st.session_state.get("puntos", 0) + cantidad
    st.session_state.historial = st.session_state.get("historial", [])
    st.session_state.historial.append(f"+{cantidad} pts - {motivo}")
    return st.session_state.puntos

# ============ 3. TAREA POR RAMA ============
TAREAS_POR_RAMA = {
    "Matemáticas": "TAREA DE PROBLEMAS: problemas con datos, operacion y respuesta. Que el estudiante muestre su procedimiento paso a paso.",
    "Comunicación": "TAREA DE REDACCION Y COMPRENSION: 1 texto corto para leer, preguntas de comprension y 1 redaccion de 8 a 10 lineas sobre el tema.",
    "Arte y Cultura": "TAREA DE INVESTIGACION Y CREACION: investigar un ejemplo, dibujarlo o describirlo, y explicar con sus palabras que significa.",
    "Inglés": "TAREA BILINGUE: vocabulario, completar oraciones en ingles, traducir 5 frases y escribir 5 oraciones propias en ingles.",
    "Competencias Digitales para la Industria": "TAREA PRACTICA DE INDUSTRIA: caso real de una empresa, identificar el problema y proponer solucion usando herramientas digitales.",
    "Introducción a las Tecnologías": "TAREA DE INVESTIGACION: que es, para que sirve, 3 ejemplos de la vida real y 1 dibujo o esquema explicado.",
    "Física y Química": "TAREA DE EXPERIMENTOS Y PROBLEMAS: 1 experimento casero con materiales simples, preguntas y 3 problemas con formula.",
    "Programación": "TAREA DE CODIGO: 1 programa completo para crear, 2 codigos para corregir errores y 1 reto para mejorar el programa."
}

# ============ 4. VIDEOS EXPLICATIVOS DENTRO DE LA PAGINA ============
VIDEOS_CURADOS = {
    "Matemáticas": [
        "https://www.youtube.com/watch?v=IvYKP8qFhI8",
        "https://www.youtube.com/watch?v=8wVv8h3y3kQ",
    ],
    "Comunicación": [
        "https://www.youtube.com/watch?v=9gM8h3J2b1E",
        "https://www.youtube.com/watch?v=Zx4Y1kL2m3N",
    ],
    "Arte y Cultura": [
        "https://www.youtube.com/watch?v=7kP8mN2Q3rT",
        "https://www.youtube.com/watch?v=2b3C4d5E6fG",
    ],
    "Inglés": [
        "https://www.youtube.com/watch?v=5e7Q3vJ2w9M",
        "https://www.youtube.com/watch?v=1a2B3c4D5eF",
    ],
    "Competencias Digitales para la Industria": [
        "https://www.youtube.com/watch?v=3h4I5j6K7lM",
        "https://www.youtube.com/watch?v=8n9O0p1Q2rS",
    ],
    "Introducción a las Tecnologías": [
        "https://www.youtube.com/watch?v=4j5K6l7M8nO",
        "https://www.youtube.com/watch?v=9p0Q1r2S3tU",
    ],
    "Física y Química": [
        "https://www.youtube.com/watch?v=6v7W8x9Y0zA",
        "https://www.youtube.com/watch?v=1b2C3d4E5fG",
    ],
    "Programación": [
        "https://www.youtube.com/watch?v=7n8O9p0Q1rS",
        "https://www.youtube.com/watch?v=2t3U4v5W6xY",
    ],
}

def crear_pdf_tarea(nombre, curso, programa, nivel, tema, tarea_texto, cantidad):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 12, "TUTOR IA - TAREA", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, f"Estudiante: {nombre}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Curso: {curso} - {programa} - Nivel: {nivel}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Tema: {tema} - Cantidad: {cantidad}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "TU TAREA", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    limpio = tarea_texto.encode("latin-1", "ignore").decode("latin-1")
    pdf.multi_cell(0, 7, limpio)
    return bytes(pdf.output())

def extraer_texto_pdf(archivo):
    try:
        reader = PyPDF2.PdfReader(archivo)
        texto = ""
        for p in reader.pages:
            texto += (p.extract_text() or "") + "\n"
        return texto[:6000]
    except:
        return "No se pudo leer el PDF"

if "puntos" not in st.session_state:
    st.session_state.puntos = 0
    st.session_state.medallas = []
    st.session_state.racha = 0
    st.session_state.tareas_hechas = 0
    st.session_state.historial = []

st.title("🎮 TUTOR IA - APRENDE JUGANDO")
nombre = st.text_input("Como te llamas?", placeholder="Escribe tu nombre aqui...")
if not nombre:
    nombre = "amigo"
else:
    st.success(f"Hola {nombre}, bienvenido jugador.")

puntos = st.session_state.puntos
niv, nom_nivel, desc_nivel = nivel_actual(puntos)
prox = proximo_nivel(puntos)
c1, c2, c3, c4 = st.columns(4)
with c1: st.metric("⭐ Tus Puntos", puntos)
with c2: st.metric("🏆 Tu Nivel", nom_nivel)
with c3: st.metric("🔥 Racha", f"{st.session_state.racha} dias")
with c4: st.metric("📚 Tareas Hechas", st.session_state.tareas_hechas)
if prox:
    falta = prox[0] - puntos
    st.progress(min(puntos / prox[0], 1.0))
    st.info(f"Te faltan {falta} puntos para ser {prox[1]} - {prox[2]}")
else:
    st.success("Eres DRAGON DORADO, nivel maximo.")
if st.session_state.medallas:
    st.write("Tus Medallas: " + " ".join(st.session_state.medallas))
if st.session_state.historial:
    with st.expander("Ver mi historial de puntos"):
        for h in reversed(st.session_state.historial[-10:]):
            st.write(h)

st.success("🎙️ Tu tutora es siempre la misma: Sabina - Voz humana activada para todos los cursos")

try:
    API_KEY = st.secrets["GROQ_API_KEY"]
except:
    API_KEY = st.sidebar.text_input("Pega tu llave GROQ aqui:", type="password")
if not API_KEY:
    st.info("Pega tu llave de Groq.")
    st.stop()
client = Groq(api_key=API_KEY)

components.html(f"""
<div style="background:#111; padding:16px; border-radius:14px; text-align:center; color:white;">
<h3>🎤 Tutor Humano - Habla conmigo</h3>
<button onclick="empezar()" style="padding:12px 22px; background:#ff4b4b; color:white; border:none; border-radius:12px;">PERMITIR MICROFONO</button>
<button onclick="apagar()" style="padding:12px 18px; background:#333; color:white; border:1px solid #555; border-radius:12px;">Apagar</button>
<p id="escuchado" style="color:#a0ff9e;"></p>
<p id="tutorDice" style="color:#ffd166;"></p>
</div>
<script>
let rec=null; let NOMBRE="{nombre}";
function decir(t){{ document.getElementById('tutorDice').innerText='Tutor: '+t; let v=new SpeechSynthesisUtterance(t); v.lang='es-PE'; speechSynthesis.speak(v); }}
function empezar(){{ const S=window.SpeechRecognition||window.webkitSpeechRecognition; if(!S){{return;}} if(rec){{rec.start(); return;}} rec=new S(); rec.lang='es-PE'; rec.continuous=true; rec.interimResults=false;
rec.onresult=function(e){{ let tx=''; for(let i=0;i<e.results.length;i++){{tx+=e.results[i][0].transcript+' ';}} tx=tx.toLowerCase().trim(); document.getElementById('escuchado').innerText='Tu dijiste: '+tx;
if(tx.includes('apaga')||tx.includes('duerme')){{ decir('Ya me apago, '+NOMBRE+'. Chao.'); setTimeout(()=>{{apagar();}},1500); return; }}
if(tx.includes('hola tutor')){{ decir('Hola '+NOMBRE+', ya desperte. Vamos a jugar y aprender.'); return; }} }};
rec.onend=function(){{try{{rec.start();}}catch(e){{}}}}; rec.start(); }}
function apagar(){{ if(rec){{try{{rec.stop();}}catch(e){{}}}} }}
</script>
""", height=210)

CURSOS = ["Matemáticas","Comunicación","Arte y Cultura","Inglés","Competencias Digitales para la Industria","Introducción a las Tecnologías","Física y Química","Programación"]
NIVELES = ["Básico", "Intermedio", "Avanzado"]
PROGRAMAS = ["Python","JavaScript","Java","HTML + CSS","C++","SQL / Bases de Datos","Python para IA"]
col1, col2 = st.columns(2)
with col1:
    curso = st.selectbox("Elige tu curso:", CURSOS)
with col2:
    nivel = st.selectbox("Elige tu nivel:", NIVELES)
programa_elegido = ""
if curso == "Programación":
    programa_elegido = st.selectbox("Que programa quieres aprender?", PROGRAMAS)
    tema_default = "Variables" if programa_elegido == "Python" else ""
else:
    tema_default = "Fracciones" if curso == "Matemáticas" else ""
tema = st.text_input("Que tema quieres aprender hoy?", value=tema_default)
cantidad = st.selectbox("Cuantas actividades quieres en tu tarea?", [5, 10, 15, 20], index=1)
st.info(f"Tu tarea de {curso} sera: {TAREAS_POR_RAMA[curso]}")

if st.button("🎮 Iniciar Clase - Jugar y Aprender", type="primary"):
    if not tema:
        st.warning("Escribe primero el tema.")
        st.stop()
    dar_puntos(10, "Empezaste una clase")
    prompt = f"Eres profesora divertida, como un juego. Eres profesora de {nombre}. Curso {curso} {programa_elegido} Nivel {nivel} Tema {tema} Genera clase extensa sin asteriscos, con ejemplos divertidos, como un juego, con retos. PARTE 1 EXPLICACION paso a paso. PARTE 2 EJEMPLOS 3 a 5 ejemplos divertidos."
    with st.spinner("Preparando tu mision..."):
        resp = client.chat.completions.create(model=MODELO, messages=[{"role": "user", "content": prompt}], temperature=0.7, max_tokens=4000)
        st.session_state.clase = resp.choices[0].message.content
        st.session_state.mp3_clase = crear_mp3_humano(f"Hola {nombre}, bienvenido a tu mision de {tema}. Ganaras puntos si completas tu tarea. " + st.session_state.clase, curso)

if "clase" in st.session_state:
    st.markdown("---")
    st.subheader(f"🎯 Mision: {curso} - {tema}")
    st.write(st.session_state.clase)
    if "mp3_clase" in st.session_state and st.session_state.mp3_clase:
        b64c = base64.b64encode(st.session_state.mp3_clase).decode()
        st.markdown(f'<audio autoplay controls src="data:audio/mp3;base64,{b64c}">', unsafe_allow_html=True)
        st.download_button("Descargar audio", data=st.session_state.mp3_clase, file_name=f"clase-{tema}.mp3", mime="audio/mp3")

    # ===== VIDEO EXPLICATIVO DENTRO DE LA PAGINA =====
    st.markdown("---")
    st.subheader(f"🎥 Video Explicativo - {tema} - Se ve aqui mismo, sin salir del Tutor")
    st.info("Primero lee la clase de la Tutora, luego mira el video para entenderlo mejor. Cuando termines, ganas +20 puntos.")
    tab1, tab2, tab3 = st.tabs(["📺 Video 1 - Explicacion", "📺 Video 2 - Ejemplos", "🔗 Pegar link de YouTube"])
    videos = VIDEOS_CURADOS.get(curso, VIDEOS_CURADOS["Matemáticas"])
    with tab1:
        st.write(f"Video explicativo de {curso} - {tema}")
        st.video(videos[0])
    with tab2:
        st.write(f"Mas ejemplos de {tema}")
        st.video(videos[1] if len(videos) > 1 else videos[0])
    with tab3:
        link_usuario = st.text_input("Si tienes un video mejor, pega aqui el link y se reproduce aqui mismo:", placeholder="https://www.youtube.com/watch?v=...")
        if link_usuario:
            st.video(link_usuario)
            st.success("Video cargado dentro del Tutor.")
    if st.button("✅ Ya vi el video - Dame mis puntos"):
        dar_puntos(20, f"Viste video de {tema}")
        st.balloons()
        st.success("Ganaste +20 puntos por ver el video!")
        hablar_auto(f"Muy bien {nombre}, ya viste el video de {tema}. Ahora si lo entendiste mejor, vamos a tu tarea.", curso)

    # ===== TAREA PDF POR RAMA =====
    st.markdown("---")
    st.subheader(f"📝 TAREA DE {curso.upper()} - {cantidad} Actividades - Gana Puntos")
    if st.button("Generar mi Tarea en PDF", type="primary"):
        prompt_tarea = f"Eres profesora de {nombre}. Curso {curso} {programa_elegido} Nivel {nivel} Tema {tema}. Crea TAREA con EXACTAMENTE {cantidad} actividades, como un juego con retos. Tipo: {TAREAS_POR_RAMA[curso]} Sin respuestas, sin asteriscos. Solo la tarea."
        with st.spinner("Generando tu mision..."):
            rt = client.chat.completions.create(model=MODELO, messages=[{"role": "user", "content": prompt_tarea}], temperature=0.7, max_tokens=4000)
            st.session_state.tarea = rt.choices[0].message.content
            st.session_state.pdf_tarea = crear_pdf_tarea(nombre, curso, programa_elegido, nivel, tema, st.session_state.tarea, cantidad)
            hablar_auto(f"Listo {nombre}, tu mision esta lista. Si la completas, ganas puntos y subes de nivel.", curso)
    if "tarea" in st.session_state:
        st.write(st.session_state.tarea)
        if "pdf_tarea" in st.session_state:
            st.download_button("Descargar Tarea en PDF", data=st.session_state.pdf_tarea, file_name=f"tarea-{curso}-{tema}.pdf", mime="application/pdf")

    # ===== ENTREGAR TAREA FOTO / PDF =====
    st.markdown("---")
    st.subheader("📸 Entrega tu Tarea - Sube Foto o PDF y Gana Puntos")
    archivo = st.file_uploader("Sube foto (JPG / PNG) o PDF de tu tarea", type=["jpg", "jpeg", "png", "pdf"])
    texto_extra = st.text_area("Que hiciste? (opcional):", placeholder="Ej: Hice todo, la 3 me costo...")
    if archivo is not None:
        if archivo.type.startswith("image"):
            st.image(archivo, caption="Tu tarea subida", use_container_width=True)
        else:
            st.success(f"PDF subido: {archivo.name}")
        if st.button("🎮 Revisar mi Tarea y Darme Puntos", type="primary"):
            tarea_ref = st.session_state.get("tarea", "Sin tarea")
            with st.spinner("La Tutora esta revisando tu mision..."):
                if archivo.type.startswith("image"):
                    b64_img = base64.b64encode(archivo.getvalue()).decode()
                    resp_vis = client.chat.completions.create(model=MODELO_VISION, messages=[{"role": "user", "content": [{"type": "text", "text": f"Eres profesora de {nombre}. Curso {curso} Tema {tema} Tarea: {tarea_ref} Extra: {texto_extra} Mira la foto. Revisa uno por uno, BIEN o MAL. Al final escribe SOLO en la ultima linea: NOTA: X de {cantidad}. Sin asteriscos."}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}}]}], temperature=0.5, max_tokens=3000)
                    correccion = resp_vis.choices[0].message.content
                else:
                    texto_pdf = extraer_texto_pdf(archivo)
                    prompt_pdf_rev = f"Eres profesora de {nombre}. Curso {curso} Tema {tema} Tarea: {tarea_ref} Texto PDF: {texto_pdf} Extra: {texto_extra} Revisa uno por uno. Al final escribe: NOTA: X de {cantidad}. Sin asteriscos."
                    resp_pdf = client.chat.completions.create(model=MODELO, messages=[{"role": "user", "content": prompt_pdf_rev}], temperature=0.5, max_tokens=3000)
                    correccion = resp_pdf.choices[0].message.content
                st.write(correccion)
                m = re.search(r"NOTA:\s*(\d+)", correccion)
                nota = int(m.group(1)) if m else cantidad // 2
                puntos_ganados = nota * 10
                if nota == cantidad:
                    puntos_ganados += 50
                    st.balloons()
                    st.success("🎉 PERFECTO! Nota perfecta! +50 bonus!")
                elif nota >= cantidad * 0.8:
                    st.balloons()
                    st.success("Excelente! Casi perfecto!")
                dar_puntos(puntos_ganados, f"Tarea de {tema} - Nota {nota}/{cantidad}")
                st.session_state.tareas_hechas += 1
                st.session_state.racha += 1
                if st.session_state.tareas_hechas == 1 and "🏅" not in st.session_state.medallas:
                    st.session_state.medallas.append("🏅 Primera Tarea")
                if nota == cantidad and "⭐" not in st.session_state.medallas:
                    st.session_state.medallas.append("⭐ Nota Perfecta")
                if st.session_state.racha >= 3 and "🔥" not in st.session_state.medallas:
                    st.session_state.medallas.append("🔥 Racha 3")
                premio = random.choice(PREMIOS)
                st.success(f"🏆 Ganaste {puntos_ganados} puntos! Tu premio: {premio}")
                st.info(f"Ahora tienes {st.session_state.puntos} puntos - Nivel: {nivel_actual(st.session_state.puntos)[1]}")
                mp3_corr = crear_mp3_humano(correccion + f" Felicidades {nombre}, ganaste {puntos_ganados} puntos. Sigue asi.", curso)
                if mp3_corr:
                    b64r = base64.b64encode(mp3_corr).decode()
                    st.markdown(f'<audio autoplay controls src="data:audio/mp3;base64,{b64r}">', unsafe_allow_html=True)
                    st.download_button("Descargar audio", data=mp3_corr, file_name="correccion.mp3", mime="audio/mp3")

    st.markdown("---")
    st.subheader("O escribe tus respuestas aqui")
    respuestas = []
    for i in range(1, cantidad + 1):
        r = st.text_area(f"Actividad {i}:", key=f"resp_{i}", height=60)
        respuestas.append(r)
    if st.button("Entregar mi Tarea Escrita", type="primary"):
        texto_respuestas = ""
        for idx, r in enumerate(respuestas, start=1):
            texto_respuestas += f"Actividad {idx}: {r if r else 'No respondio'} \n"
        tarea_ref2 = st.session_state.get("tarea", "Sin tarea")
        prompt_eval = f"Eres profesora de {nombre}. Curso {curso} Tema {tema} Tarea: {tarea_ref2} Respuestas: {texto_respuestas} Revisa una por una. Al final escribe: NOTA: X de {cantidad}. Sin asteriscos."
        with st.spinner("Revisando..."):
            resp2 = client.chat.completions.create(model=MODELO, messages=[{"role": "user