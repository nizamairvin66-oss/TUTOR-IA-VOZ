import streamlit as st
import re
from gtts import gTTS
import io
import base64
from groq import Groq

st.set_page_config(page_title="TUTOR IA - Irvin", page_icon="🎓", layout="wide")

# ---------- MODELO NUEVO QUE SI FUNCIONA ----------
MODELO = "openai/gpt-oss-120b"
MODELO_VOZ = "whisper-large-v3-turbo"

def limpiar_para_voz(texto):
    texto = re.sub(r'\*+', '', texto)
    texto = re.sub(r'#+', '', texto)
    texto = re.sub(r'[_`~>]', '', texto)
    texto = texto.replace('✅', 'Correcto.').replace('❌', 'Incorrecto.')
    return texto.strip()

def hablar(texto, lang='es'):
    try:
        texto_limpio = limpiar_para_voz(texto)
        if not texto_limpio:
            return
        tts = gTTS(text=texto_limpio[:4000], lang=lang, slow=False)
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)
        b64 = base64.b64encode(buf.read()).decode()
        st.markdown(f'<audio autoplay controls src="data:audio/mp3;base64,{b64}">', unsafe_allow_html=True)
    except Exception as e:
        st.warning(f"No se pudo reproducir voz: {e}")

def escuchar_audio(audio_file, client):
    try:
        # Groq Whisper entiende lo que dices
        trans = client.audio.transcriptions.create(
            file=(audio_file.name, audio_file.getvalue()),
            model=MODELO_VOZ,
            language="es",
            response_format="text"
        )
        return str(trans).lower()
    except Exception as e:
        st.warning(f"No te pude escuchar bien: {e}")
        return ""

st.title("🎓 TUTOR IA - Tu Profesor Personal")
st.markdown("**Hola Irvin, elige tu curso, tu nivel y empezamos tu clase extensa.**")

try:
    API_KEY = st.secrets["GROQ_API_KEY"]
except:
    API_KEY = st.sidebar.text_input("🔑 Pega tu llave GROQ aquí:", type="password")

if not API_KEY:
    st.info("👆 Pega tu llave de Groq en la barra de la izquierda para activar el Tutor.")
    st.stop()

client = Groq(api_key=API_KEY)

CURSOS = [
    "Matemáticas",
    "Comunicación",
    "Arte y Cultura",
    "Inglés",
    "Competencias Digitales para la Industria",
    "Introducción a las Tecnologías",
    "Física y Química",
    "Programación",
]

NIVELES = ["Básico", "Intermedio", "Avanzado"]

PROGRAMAS = [
    "Python",
    "JavaScript",
    "Java",
    "HTML + CSS",
    "C++",
    "SQL / Bases de Datos",
    "Python para IA",
]

col1, col2 = st.columns(2)
with col1:
    curso = st.selectbox("📚 Elige tu curso:", CURSOS)
with col2:
    nivel = st.selectbox("📊 Elige tu nivel:", NIVELES)

programa_elegido = ""
if curso == "Programación":
    programa_elegido = st.selectbox("💻 ¿Qué programa quieres aprender?", PROGRAMAS)
    st.success(f"Vas a aprender {programa_elegido} - Nivel {nivel}")
    tema_default = "Variables" if programa_elegido == "Python" else ""
else:
    tema_default = "Fracciones" if curso == "Matemáticas" else ""

tema = st.text_input("✏️ ¿Qué tema quieres aprender hoy?", value=tema_default)

# ---------- INTERFAZ DESPERTAR CON PALABRA MAGICA ----------
st.markdown("---")
st.subheader("🎤 Despertar al Tutor con la Palabra Mágica")

if "tutor_activo" not in st.session_state:
    st.session_state.tutor_activo = False
if "ultimo_audio" not in st.session_state:
    st.session_state.ultimo_audio = ""

c1, c2, c3 = st.columns(3)
with c1:
    activar = st.button("🎤 Activar Tutor")
with c2:
    apagar = st.button("🔴 Apagar Tutor")
with c3:
    probar_voz = st.button("🔊 Probar voz")

if probar_voz:
    hablar("Hola Irvin, te escucho. Soy tu tutor. Vamos a aprender juntos, despacito y paso a paso.")

if activar:
    st.session_state.tutor_activo = True
    hablar("Hola Irvin, te escucho. Di Hola Tutor para empezar.")
if apagar:
    st.session_state.tutor_activo = False

if st.session_state.tutor_activo:
    st.markdown("### 🟢 Micrófono Encendido - Di **Hola Tutor**")
    st.info("Aprieta el micrófono de abajo, di HOLA TUTOR, y el Tutor va a despertar.")
    audio = st.audio_input("🎙️ Aprieta aquí y di: Hola Tutor")
    if audio is not None:
        texto_escuchado = escuchar_audio(audio, client)
        if texto_escuchado:
            st.write(f"Te escuché decir: *{texto_escuchado}*")
            if "hola tutor" in texto_escuchado or "hola" in texto_escuchado:
                st.success("✨ ¡Hola Tutor detectado! ¡Ya desperté, Irvin!")
                hablar("Hola Irvin, ya desperté. ¿Qué quieres aprender hoy? Elige tu curso y aprieta Iniciar Clase Extensa.")
                # Si dijo un tema con la voz, lo guardamos
                if "fracciones" in texto_escuchado:
                    st.info("Te escuché decir Fracciones. Ya puedes apretar Iniciar Clase Extensa.")
            else:
                st.warning("Te escuché, pero no dijiste la palabra mágica. Di HOLA TUTOR.")
else:
    st.markdown("### 🔴 Micrófono Apagado - Aprieta Activar Tutor")

# ---------- GENERAR CLASE EXTENSA ----------
if st.button("▶️ Iniciar Clase Extensa", type="primary"):
    if not tema:
        st.warning("Escribe primero el tema, Irvin.")
        st.stop()

    if curso == "Inglés":
        idioma_extra = "Si el curso es Inglés, explica primero en INGLES y luego en ESPANOL frase por frase, bilingue."
    else:
        idioma_extra = "Todo en ESPANOL, nunca en ingles."

    if curso == "Programación":
        extra_prog = (
            f"Este es un curso de Programacion, lenguaje: {programa_elegido}. "
            "En los ejemplos, muestra codigo real que si funciona, con comentarios linea por linea. "
            "En los ejercicios, pon ejercicios para COMPLETAR codigo. "
            "Explica cada linea de codigo como si Irvin nunca hubiera programado."
        )
    else:
        extra_prog = ""

    prompt = (
        "Eres un profesor paciente, amable, que explica paso a paso. "
        "No eres robot, eres el profesor de Irvin. "
        f"{idioma_extra} "
        f"{extra_prog} "
        f"Curso: {curso} - Programa: {programa_elegido} - Nivel: {nivel} - Tema: {tema} "
        "Genera una clase extensa sin asteriscos, usa solo texto plano: "
        "PARTE 1: EXPLICACION. Explica el tema como si Irvin tuviera 15 anos, despacito, paso a paso. "
        "Pregunta: Hasta aqui me comprendes? "
        "PARTE 2: EJEMPLOS. Dame 3 a 5 ejemplos completos, del mas facil al mas dificil. "
        "Si es Matematicas: Datos, Planteamiento, Solucion paso a paso, Respuesta. "
        "Si es Programacion: Codigo completo, explicacion linea por linea, que resultado da. "
        "PARTE 3: EJERCICIOS. Crea 10 ejercicios para que Irvin responda. "
        "Si es Programacion: 5 para completar codigo y 5 para corregir errores. "
        "Formato: Ejercicio 1: [pregunta] hasta Ejercicio 10. No des las respuestas. "
        "Al final, di: Ya Irvin, ahora responde los 10 ejercicios abajo, yo te los reviso uno por uno."
    )

    with st.spinner("Tu tutor está preparando tu clase extensa..."):
        resp = client.chat.completions.create(
            model=MODELO,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=4000
        )
        st.session_state.clase = resp.choices[0].message.content

if "clase" in st.session_state:
    st.markdown("---")
    titulo_clase = f"📖 Clase: {curso}"
    if programa_elegido:
        titulo_clase += f" - {programa_elegido}"
    titulo_clase += f" - {nivel} - {tema}"
    st.subheader(titulo_clase)
    st.write(st.session_state.clase)
    if st.button("🗣️ Escuchar clase con voz"):
        hablar(st.session_state.clase, lang='es')

    st.markdown("---")
    st.subheader("✏️ Ahora tú: 10 Ejercicios - Responde aquí")
    st.info("Escribe tu respuesta en cada cajita. Al final aprieta REVISAR.")

    respuestas = []
    for i in range(1, 11):
        if curso == "Programación":
            r = st.text_area(f"Ejercicio {i} - Tu respuesta / tu codigo:", key=f"resp_{i}", height=70, placeholder="Escribe aqui tu codigo o tu respuesta...")
        else:
            r = st.text_input(f"Ejercicio {i} - Tu respuesta:", key=f"resp_{i}", placeholder="Escribe aqui tu respuesta...")
        respuestas.append(r)

    if st.button("✅ Revisar mis 10 ejercicios", type="primary"):
        texto_respuestas = ""
        for idx, r in enumerate(respuestas, start=1):
            texto_respuestas += f"Ejercicio {idx}: Respuesta: {r if r else 'No respondio'} \n"

        prompt_eval = (
            "Eres el profesor de Irvin, paciente, paso a paso, sin asteriscos. "
            f"Curso: {curso} - Programa: {programa_elegido} - Nivel: {nivel} - Tema: {tema} "
            f"Clase que diste: {st.session_state.clase} "
            f"Respuestas de Irvin: {texto_respuestas} "
            "Tu tarea: 1. Evalua los 10 ejercicios uno por uno. Di si esta BIEN o MAL. "
            "2. Dale su nota: X de 10. "
            "3. Para cada ejercicio MAL, explicale A DETALLE en que se equivoco y como se hace bien paso a paso. "
            "Si es programacion, muestra el codigo corregido. "
            "4. Para los que estan BIEN, felicitalo. "
            "5. Termina preguntando si quiere que le expliques de nuevo con otro metodo. "
            "Habla como profesor, en espanol. Si es Ingles, bilingue ingles y luego espanol. No uses asteriscos."
        )

        with st.spinner("Tu tutor está revisando tus 10 ejercicios..."):
            resp2 = client.chat.completions.create(
                model=MODELO,
                messages=[{"role": "user", "content": prompt_eval}],
                temperature=0.6,
                max_tokens=4000
            )
            correccion = resp2.choices[0].message.content
            st.markdown("---")
            st.subheader("📊 Resultado de tu Tutor")
            st.write(correccion)
            if st.button("🗣️ Escuchar corrección con voz"):
                hablar(correccion, lang='es')

    if st.button("😕 No entendí, explícame con otro método"):
        prompt_otro = (
            f"Eres el profesor de Irvin. Irvin no entendio el tema {tema} "
            f"de {curso} {programa_elegido} nivel {nivel}. "
            "Explicaselo de nuevo pero con OTRO metodo, "
            "con un ejemplo de la vida real de Tumbes, despacito, paso a paso. "
            "Si es programacion, con otro ejemplo de codigo mas facil. "
            "Sin asteriscos. Solo espanol, salvo que sea Ingles que es bilingue."
        )
        resp3 = client.chat.completions.create(
            model=MODELO,
            messages=[{"role": "user", "content": prompt_otro}],
            temperature=0.7,
            max_tokens=2000
        )
        otra = resp3.choices[0].message.content
        st.write(otra)
        hablar(otra, lang='es')