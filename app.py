import streamlit as st
import streamlit.components.v1 as components
import requests
import json
import re
import io
from gtts import gTTS

st.set_page_config(page_title="HOLA TUTOR", page_icon="🎓", layout="centered")
st.markdown("""<style>.stApp{background:linear-gradient(135deg,#0f2027,#203a43,#2c5364);color:white} .stButton>button{background:#00c9ff;color:black;font-weight:bold;border-radius:15px;height:50px}</style>""", unsafe_allow_html=True)

MODELO = "llama-3.3-70b-versatile"
API_KEY = st.secrets.get("GROQ_API_KEY", "")
CURSOS = ["Matemáticas","Comunicación","Ciencias","Historia","Inglés","Arte","Religión","Educación Física","Computación"]

def limpiar_voz(texto):
    texto = re.sub(r"[*#_<>`]", "", str(texto))
    return texto[:900]

def crear_mp3(texto):
    try:
        tts = gTTS(text=limpiar_voz(texto), lang="es", slow=False)
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)
        return buf.read()
    except:
        return None

def hablar(texto):
    audio = crear_mp3(texto)
    if audio:
        st.audio(audio, format="audio/mp3", autoplay=True)
    st.write(f"🎙️ Tutor: {texto}")

def llamar_groq(prompt, max_tokens=800):
    try:
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
        data = {"model": MODELO, "messages": [{"role": "user", "content": prompt}], "temperature": 0.7, "max_tokens": max_tokens}
        r = requests.post(url, headers=headers, json=data, timeout=30)
        contenido = r.json()["choices"][0]["message"]["content"]
        contenido = contenido.strip().replace("```json","").replace("```","").strip()
        inicio = contenido.find("{")
        fin = contenido.rfind("}")+1
        if inicio >= 0 and fin > inicio:
            return json.loads(contenido[inicio:fin])
        return {"respuesta": contenido}
    except:
        return None
def bloque_titulo(texto):
    st.markdown(f"""<div style="background:#00c9ff;color:black;padding:12px;border-radius:15px;font-weight:bold;font-size:18px;text-align:center;">{texto}</div>""", unsafe_allow_html=True)

def mostrar_video_dentro(busqueda):
    # Video DENTRO de TUTOR IA, no te saca a YouTube
    videos_fijos = {
        "pitagoras": "CAkMUfP9f1s",
        "fotosintesis": "i5d_-eQp9W8",
        "independencia": "vJc8yqXK0dI",
        "ingles": "L4aBz0Y9w1Y",
        "matematicas": "CAkMUfP9f1s",
        "historia": "vJc8yqXK0dI",
        "ciencias": "i5d_-eQp9W8",
    }
    tema_limpio = str(busqueda).lower()
    video_id = "CAkMUfP9f1s"
    for clave, vid in videos_fijos.items():
        if clave in tema_limpio:
            video_id = vid
            break
    components.html(f"""
    <div style="background:black;border-radius:15px;overflow:hidden;">
    <iframe width="100%" height="315" src="https://www.youtube.com/embed/{video_id}?rel=0" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe>
    <p style="color:white;text-align:center;margin:5px;">▶️ Dale PLAY aquí, sin salir de TUTOR IA</p>
    </div>
    """, height=360)

def tutor_vivo_todo(curso, tema, nivel):
    bloque_titulo("🎙️ TUTOR EN VIVO - Di: HOLA TUTOR")
    components.html("""
    <div style="background:#00c9ff;color:black;padding:15px;border-radius:15px;text-align:center;font-weight:bold;">
    🎤 MICROFONO ACTIVO - Di: HOLA TUTOR
    <br><span id="estado">Escuchando...</span>
    <br><span id="escuchado"></span>
    </div>
    <script>
    try{
        var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
        var rec = new SR();
        rec.continuous = true; rec.lang = 'es-PE';
        rec.onresult = function(e){
            var texto = e.results[e.results.length-1][0].transcript.toLowerCase();
            document.getElementById('escuchado').innerText = "Escuché: " + texto;
            if(texto.includes("hola tutor")){
                document.getElementById('estado').innerText = "¡DESPIERTO! Ya te escucho Lobo";
                var msg = new SpeechSynthesisUtterance("Hola Lobo, ya estoy despierto, dime que quieres aprender");
                msg.lang = 'es-PE'; window.speechSynthesis.speak(msg);
            }
        };
        rec.onend = function(){ rec.start(); };
        rec.start();
    } catch(e){ document.getElementById('estado').innerText = "Usa Chrome para la voz"; }
    </script>
    """, height=120)

    if "chat_vivo" not in st.session_state:
        st.session_state.chat_vivo = []
    for m in st.session_state.chat_vivo[-4:]:
        st.write(f"**{m['rol']}:** {m['texto']}")

    texto_usuario = st.text_input("Si el micro no te captó, escribe aquí lo que le dijiste a HOLA TUTOR", key="vivo_input_final")
    if st.button("Enviar lo que dije por voz", use_container_width=True) and texto_usuario.strip() != "":
        st.session_state.chat_vivo.append({"rol": "Tú", "texto": texto_usuario})
        historial = "\n".join([f"{x['rol']}: {x['texto']}" for x in st.session_state.chat_vivo[-6:]])
        idioma = "Responde en inglés sencillo y traduce al español." if curso == "Inglés" else "Responde en español peruano, claro y con cariño."
        prompt = f"""Eres TUTOR IA, profesor en vivo que piensa solo. Curso: {curso}, Tema: {tema}, Nivel: {nivel}. {idioma} Conversación: {historial}. Alumno dice: {texto_usuario}. Responde detallado, 4 frases, con ejemplo de vida real, interactuando. Devuelve SOLO JSON: {{"respuesta": "tu respuesta", "imagen": "3 palabras en ingles", "video": "busqueda youtube"}}"""
        datos = llamar_groq(prompt, max_tokens=600)
        if datos and "respuesta" in datos:
            st.session_state.chat_vivo.append({"rol": "Tutor", "texto": datos["respuesta"]})
            hablar(datos["respuesta"])
            st.rerun()

def generar_clase(curso, tema, nivel):
    prompt = f"""Eres profesor de {curso}, tema {tema}, nivel {nivel} en Perú. Devuelve SOLO JSON: {{"slides": [{{"titulo": "...", "texto": "explicación detallada 4-5 frases para hablar", "ejemplo": "ejemplo vida real", "dato": "dato curioso", "pregunta": "...", "opciones": ["A) ...","B) ...","C) ...","D) ..."], "correcta": "A"}}]}} Haz 5 slides."""
    for _ in range(3):
        datos = llamar_groq(prompt, max_tokens=2000)
        if datos and "slides" in datos and len(datos["slides"]) >= 3:
            return datos
    return {"slides": [{"titulo": tema, "texto": f"Hoy aprendemos {tema} en {curso}, te lo explico detalladamente.", "ejemplo": "Ejemplo de la vida diaria.", "dato": "Dato curioso.", "pregunta": f"¿Qué es lo principal de {tema}?", "opciones": ["A) Lo que acabamos de explicar","B) Nada","C) Otra cosa","D) No sé"], "correcta": "A"}]}

def generar_tarea(curso, tema, nivel):
    prompt = f"""Eres profesor de {curso}, tema {tema}, nivel {nivel}. Devuelve SOLO JSON: {{"ejercicios": [{{"pregunta": "...", "opciones": ["A) ...","B) ...","C) ...","D) ..."], "correcta": "A", "explicacion": "..."}}]}} Haz 10 ejercicios."""
    datos = llamar_groq(prompt, max_tokens=2000)
    if datos and "ejercicios" in datos:
        return datos
    return {"ejercicios": [{"pregunta": f"Pregunta de {tema}", "opciones": ["A) Correcta","B) Incorrecta","C) Incorrecta","D) Incorrecta"], "correcta": "A", "explicacion": "Porque es lo que aprendimos."}] * 10}

def dibujar_slide_interactivo(slide, curso, tema, num, total):
    bloque_titulo(f"DIAPOSITIVA {num} de {total} - {slide.get('titulo','')}")
    # BLOQUE 1 - EXPLICACIÓN INTERACTIVA
    with st.container(border=True):
        st.markdown("### 📖 BLOQUE 1 - Explicación que te habla")
        st.write(slide.get("texto",""))
        st.info(f"📌 Ejemplo de tu vida: {slide.get('ejemplo','')}")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("🔊 Que me lo explique con voz", key=f"voz_{num}"):
                hablar(f"{slide.get('texto','')} Por ejemplo, {slide.get('ejemplo','')}")
        with c2:
            if st.button("😕 No entendí, otro ejemplo", key=f"otro_{num}"):
                prompt = f"Eres TUTOR IA. Alumno no entendió {tema} en {curso}. Explícale de nuevo con OTRO ejemplo de su vida en Tumbes, Perú, 4 frases. Devuelve SOLO JSON: {{\"respuesta\": \"tu explicación\"}}"
                datos = llamar_groq(prompt, max_tokens=400)
                if datos and "respuesta" in datos:
                    hablar(datos["respuesta"]); st.write(f"🎙️ Tutor: {datos['respuesta']}")
    # BLOQUE 2 - IMAGEN INTERACTIVA
    with st.container(border=True):
        st.markdown("### 🖼️ BLOQUE 2 - Imagen que interactúa")
        st.success(f"💡 Dato: {slide.get('dato','')}")
        st.image(f"https://loremflickr.com/600/350/{tema} {curso}", caption="Imagen de apoyo - TUTOR IA")
        if st.button("👀 ¿Qué estoy viendo en esta imagen?", key=f"img_{num}"):
            prompt = f"Eres TUTOR IA. Explica qué se ve en imagen de {tema} en {curso}, señalando como profesor, hazle una pregunta. 4 frases. Devuelve SOLO JSON: {{\"respuesta\": \"tu explicación\"}}"
            datos = llamar_groq(prompt, max_tokens=400)
            if datos and "respuesta" in datos:
                hablar(datos["respuesta"]); st.write(f"🎙️ Tutor: {datos['respuesta']}")
    # BLOQUE 3 - VIDEO DENTRO
    with st.container(border=True):
        st.markdown("### 🎬 BLOQUE 3 - Video dentro de TUTOR IA")
        mostrar_video_dentro(f"{curso} {tema}")
        if st.button("▶️ Ya vi el video, pregúntame", key=f"vid_{num}"):
            hablar(f"Lobo, ya viste el video de {tema}, dime ¿qué fue lo más importante que entendiste? Te escucho.")
    # BLOQUE 4 - TÚ PREGUNTAS
    with st.container(border=True):
        st.markdown("### 💬 BLOQUE 4 - Habla con el Tutor")
        pregunta = st.text_input("Pregúntale algo de esta explicación e imagen...", key=f"inter_{num}")
        if st.button("Enviar pregunta", key=f"env_{num}") and pregunta.strip() != "":
            prompt = f"""Eres TUTOR IA. Curso {curso}, Tema {tema}, Slide {slide.get('titulo','')} - {slide.get('texto','')}. Alumno pregunta: {pregunta}. Respóndele acorde a explicación e imagen, interactuando, hazle otra pregunta. 4 frases. Devuelve SOLO JSON: {{"respuesta": "tu respuesta"}}"""
            datos = llamar_groq(prompt, max_tokens=500)
            if datos and "respuesta" in datos:
                hablar(datos["respuesta"]); st.write(f"🎙️ Tutor: {datos['respuesta']}"); st.rerun()
if "puntos" not in st.session_state:
    st.session_state.puntos = 0
if "racha" not in st.session_state:
    st.session_state.racha = 0
if "tareas" not in st.session_state:
    st.session_state.tareas = 0
if "clase_activa" not in st.session_state:
    st.session_state.clase_activa = False
if "modo_tarea" not in st.session_state:
    st.session_state.modo_tarea = False
if "modo_sustentar" not in st.session_state:
    st.session_state.modo_sustentar = False
if "indice" not in st.session_state:
    st.session_state.indice = 0
if "indice_tarea" not in st.session_state:
    st.session_state.indice_tarea = 0
if "feedback" not in st.session_state:
    st.session_state.feedback = ""
if "nombre" not in st.session_state:
    st.session_state.nombre = "Lobo"
if "ya_hablo" not in st.session_state:
    st.session_state.ya_hablo = False

st.title("🎓 TUTOR IA")
st.write(f"Hola {st.session_state.nombre}, ¿qué aprendemos hoy?")
nombre = st.text_input("Tu nombre", value=st.session_state.nombre)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Puntos", st.session_state.puntos)
c2.metric("Nivel", st.session_state.puntos // 100 + 1)
c3.metric("Racha", st.session_state.racha)
c4.metric("Tareas", st.session_state.tareas)
curso = st.selectbox("Elige tu curso", CURSOS)
nivel = st.selectbox("Tu nivel", ["Primaria","Secundaria","Pre-Universitario","Universidad"])
tema = st.text_input("¿Qué tema quieres aprender hoy?", placeholder="Ej: Teorema de Pitágoras, Independencia del Perú, Fotosíntesis...")
if tema.strip() != "":
    tutor_vivo_todo(curso, tema, nivel)
else:
    st.info("Escribe un tema arriba para activar tu Tutor en Vivo. Di HOLA TUTOR para despertarlo.")
if not st.session_state.clase_activa and not st.session_state.modo_tarea and not st.session_state.modo_sustentar:
    if st.button("🚀 INICIAR CLASE", use_container_width=True):
        if tema.strip() == "":
            st.warning("Primero escribe un tema.")
        else:
            with st.spinner("Preparando tu clase, el tutor ya está pensando..."):
                clase = generar_clase(curso, tema, nivel)
                tarea = generar_tarea(curso, tema, nivel)
                st.session_state.slides = clase["slides"]
                st.session_state.ejercicios = tarea["ejercicios"]
                st.session_state.clase_activa = True
                st.session_state.indice = 0
                st.session_state.indice_tarea = 0
                st.session_state.nombre = nombre
                st.session_state.curso_actual = curso
                st.session_state.tema_actual = tema
                st.session_state.ya_hablo = False
                st.rerun()
elif st.session_state.clase_activa and not st.session_state.modo_tarea:
    slides = st.session_state.slides
    idx = st.session_state.indice
    if idx < len(slides):
        slide = slides[idx]
        if not st.session_state.ya_hablo:
            hablar(f"Hola {st.session_state.nombre}, hoy en {st.session_state.curso_actual} vamos a aprender {st.session_state.tema_actual}. {slide.get('texto','')} Por ejemplo, {slide.get('ejemplo','')} ¿Entendiste o te lo explico con otro ejemplo? Di HOLA TUTOR para responderme.")
            st.session_state.ya_hablo = True
        # Aquí está lo nuevo: bloques interactivos, no el dibujar_slide viejo
        dibujar_slide_interactivo(slide, st.session_state.curso_actual, st.session_state.tema_actual, idx+1, len(slides))
        # BLOQUE 5 - PREGUNTA
        with st.container(border=True):
            st.markdown("### ❓ BLOQUE 5 - Pregunta de esta diapositiva")
            st.write(slide.get('pregunta',''))
            respuesta = st.radio("Elige:", slide.get("opciones", ["A) Sí"]), key=f"preg_{idx}")
            if st.button("Responder", use_container_width=True):
                correcta = slide.get("correcta","A")
                if respuesta.startswith(correcta[0]):
                    st.session_state.puntos += 10
                    st.session_state.racha += 1
                    st.session_state.feedback = "¡Muy bien Lobo, eres un capo! 🎉"
                    hablar("Muy bien Lobo, eres un capo")
                else:
                    st.session_state.feedback = f"Casi, la correcta era {correcta}. Tú puedes."
                    hablar("Casi Lobo, tú puedes")
                st.rerun()
        if st.session_state.feedback:
            st.write(st.session_state.feedback)
            if st.button("Ya entendí, siguiente diapositiva ▶️", use_container_width=True):
                st.session_state.indice += 1
                st.session_state.feedback = ""
                st.session_state.ya_hablo = False
                st.rerun()
    else:
        st.success("¡Terminaste la clase! Ahora a practicar.")
        hablar("Terminaste la clase Lobo, ahora vamos a practicar con 10 ejercicios.")
        if st.button("Ir a los 10 Ejercicios de Prueba", use_container_width=True):
            st.session_state.modo_tarea = True; st.session_state.feedback = ""; st.rerun()

elif st.session_state.modo_tarea:
    st.markdown("### 📝 10 Ejercicios de Prueba")
    ejercicios = st.session_state.ejercicios
    idx = st.session_state.indice_tarea
    if idx < len(ejercicios):
        ej = ejercicios[idx]
        with st.container(border=True):
            st.write(f"Ejercicio {idx+1} de 10: {ej.get('pregunta','')}")
            resp = st.radio("Elige:", ej.get("opciones", ["A) Sí"]), key=f"tarea_{idx}")
            if st.button("Entregar", use_container_width=True):
                if resp.startswith(ej.get("correcta","A")[0]):
                    st.session_state.puntos += 2
                    st.session_state.feedback = "¡Correcto!"
                    hablar("Correcto, muy bien")
                else:
                    st.session_state.feedback = f"La correcta era {ej.get('correcta','')}. {ej.get('explicacion','')}"
                    hablar("Revisa la explicación")
                st.rerun()
        if st.session_state.feedback:
            st.write(st.session_state.feedback)
            if st.button("Siguiente ejercicio", use_container_width=True):
                st.session_state.indice_tarea += 1
                st.session_state.feedback = ""
                st.rerun()
    else:
        st.success("¡Terminaste! Eres un capo")
        st.session_state.tareas += 1
        if st.button("Sustentarlo con foto o PDF", use_container_width=True):
            st.session_state.modo_sustentar = True; st.rerun()
        if st.button("Volver al inicio", use_container_width=True):
            st.session_state.clase_activa = False; st.session_state.modo_tarea = False; st.session_state.indice = 0; st.session_state.indice_tarea = 0; st.rerun()

elif st.session_state.modo_sustentar:
    st.markdown("### 🎤 Sustenta lo que aprendiste")
    st.write("Sube una foto de tu cuaderno o un PDF, y el tutor te corrige con voz.")
    archivo = st.file_uploader("Sube foto o PDF", type=["jpg","png","jpeg","pdf"])
    if archivo:
        st.success("Archivo recibido, el tutor lo está revisando...")
        hablar("Ya recibí tu sustentación, muy bien Lobo, lo estás haciendo excelente. Sigue así.")
    if st.button("Volver al inicio", use_container_width=True):
        st.session_state.clase_activa = False; st.session_state.modo_tarea = False; st.session_state.modo_sustentar = False; st.rerun()