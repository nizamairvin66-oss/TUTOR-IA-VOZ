import streamlit as st
import re
from gtts import gTTS
import io
import base64
from groq import Groq

st.set_page_config(page_title="TUTOR IA - Irvin", page_icon="🎓", layout="wide")

# ---------- LIMPIAR TEXTO PARA VOZ (SIN ASTERISCO) ----------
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

# ---------- CONFIG ----------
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

# ---------- CURSOS COMPLETOS ----------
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

# Si es Programación, elegir programa
programa_elegido = ""
if curso == "Programación":
    programa_elegido = st.selectbox("💻 ¿Qué programa quieres aprender?", PROGRAMAS)
    st.success(f"Vas a aprender {programa_elegido} - Nivel {nivel}")
    tema_default = "Variables" if programa_elegido == "Python" else ""
else:
    tema_default = "Fracciones" if curso == "Matemáticas" else ""

tema = st.text_input("✏️ ¿Qué tema quieres aprender hoy? Ej: Fracciones, Verb to be, Variables, Cultura Mochica, Mi primera página", value=tema_default)

# ---------- BOTONES TUTOR ----------
c1, c2, c3 = st.columns(3)
with c1:
    activar = st.button("🎤 Activar Tutor")
with c2:
    apagar = st.button("🔴 Apagar Tutor")
with c3:
    probar_voz = st.button("🔊 Probar voz")

if probar_voz:
    hablar("Hola Irvin, te escucho. Soy tu tutor. Vamos a aprender juntos, despacito y paso a paso.")

if "tutor_activo" not in st.session_state:
    st.session_state.tutor_activo = False
if activar:
    st.session_state.tutor_activo = True
    hablar("Hola Irvin, te escucho. Di Hola Tutor para empezar.")
if apagar:
    st.session_state.tutor_activo = False

st.markdown(f"Micrófono: {'🟢 Encendido - Di **Hola Tutor**' if st.session_state.tutor_activo else '🔴 Micrófono apagado'}")

# ---------- GENERAR CLASE EXTENSA ----------
if st.button("▶️ Iniciar Clase Extensa", type="primary"):
    if not tema:
        st.warning("Escribe primero el tema, Irvin.")
        st.stop()
    
    es_ingles = (curso == "Inglés")
    if es_ingles:
        idioma_extra = "Si el curso es Inglés, explica primero en INGLÉS y luego en ESPAÑOL frase por frase, bilingüe."
    else:
        idioma_extra = "Todo en ESPAÑOL, nunca en inglés."

    # Instrucción especial para Programación
    if curso == "Programación":
        extra_prog = f"""
        Este es un curso de Programación, lenguaje: {programa_elegido}.
        - En los ejemplos, muestra código real que sí funciona en {programa_elegido}, con comentarios línea por línea.
        - En los ejercicios, pon ejercicios para COMPLETAR código, por ejemplo: completa la línea que falta, corrige el error, qué imprime este código.
        - Explica cada línea de código como si Irvin nunca hubiera programado.
        """
    else:
        extra_prog = ""

    prompt = f"""
    Eres un profesor paciente, amable, que explica paso a paso. No eres robot, eres el profesor de Irvin.
    {idioma_extra}
    {extra_prog}
    Curso: {curso} - Programa: {programa_elegido} - Nivel: {nivel} - Tema: {tema}
    
    Genera una clase extensa en este formato EXACTO, sin asteriscos, usa solo texto plano:

    PARTE 1: EXPLICACION
    Explica el tema como si Irvin tuviera 15 años, despacito, paso a paso. Pregunta: ¿Hasta aquí me comprendes?

    PARTE 2: EJEMPLOS (3 a 5 ejemplos)
    Dame 3 a 5 ejemplos completos, del más fácil al más difícil.
    Si es Matemáticas: Datos, Planteamiento, Solución paso a paso, Respuesta.
    Si es Programación: Código completo, explicación línea por línea, qué resultado da.
    Si es otro curso: Ejemplo, explicación, por qué es así.

    PARTE 3: EJERCICIOS (10 ejercicios)
    Crea 10 ejercicios para que Irvin responda. Mezcla: completar, calcular, elegir y problemas con texto.
    Si es Programación: 5 ejercicios para completar código y 5 para corregir errores o decir qué imprime.
    Formato:
    Ejercicio 1: [pregunta]
    Ejercicio 2: [pregunta]
    ... hasta 10.
    No des las respuestas aquí.

    Al final, di: Ya Irvin, ahora responde los 10 ejercicios abajo, yo te los reviso uno por uno.
    """
    with st.spinner("Tu tutor está preparando tu clase extensa..."):
        resp = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role":"user","content":prompt}],
            temperature=0.7,
            max_tokens=4000
        )
        clase = resp.choices[0].message.content
        st.session_state.clase = clase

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

    # ---------- 10 EJERCICIOS ----------
    st.markdown("---")
    st.subheader("✏️ Ahora tú: 10 Ejercicios - Responde aquí")
    st.info("Escribe tu respuesta en cada cajita. Si es Programación, escribe el código que falta. Al final aprieta REVISAR y el Tutor te dice cuáles están bien y te explica a detalle en qué te equivocaste.")

    respuestas = []
    for i in range(1, 11):
        # Para programación, cajita más grande
        if curso == "Programación":
            r = st.text_area(f"Ejercicio {i} - Tu respuesta / tu código:", key=f"resp_{i}", height=70, placeholder="Escribe aquí tu código o tu respuesta...")
        else:
            r = st.text_input(f"Ejercicio {i} - Tu respuesta:", key=f"resp_{i}", placeholder="Escribe aquí tu respuesta o tu procedimiento...")
        respuestas.append(r)
    
    st.session_state.respuestas_usuario = respuestas

    if st.button("✅ Revisar mis 10 ejercicios", type="primary"):
        texto_respuestas = ""
        for idx, r in enumerate(respuestas, start=1):
            texto_respuestas += f"Ejercicio {idx}: Respuesta del estudiante: {r if r else 'No respondió'} \n"

        prompt_eval = f"""
        Eres el profesor de Irvin, paciente, paso a paso, sin asteriscos.
        Curso: {curso} - Programa: {programa_elegido} - Nivel: {nivel} - Tema: {tema}
        Clase que diste: {st.session_state.clase}
        Respuestas de Irvin:
        {texto_respuestas}

        Tu tarea:
        1. Evalúa los 10 ejercicios uno por uno. Di si está BIEN o MAL.
        2. Dale su nota: X de 10.
        3. Para cada ejercicio MAL, explícale A DETALLE en qué se equivocó: qué dato usó mal, qué línea de código le faltó, qué paso hizo mal, y cómo se hace bien paso a paso. Si es programación, muestra el código corregido.
        4. Para los que están BIEN, felicítalo.
        5. Termina preguntando: ¿Quieres que te explique de nuevo con otro método el ejercicio donde más te equivocaste?
        Habla como profesor, con voz de tutor, en español. Si es Inglés, bilingüe inglés y luego español.
        No uses asteriscos.
        """
        with st.spinner("Tu tutor está revisando tus 10 ejercicios..."):
            resp2 = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role":"user","content":prompt_eval}],
                temperature=0.6,
                max_tokens=4000
            )
            correccion = resp2.choices[0].message.content
            st.session_state.correccion = correccion
            st.markdown("---")
            st.subheader("📊 Resultado de tu Tutor")
            st.write(correccion)
            if st.button("🗣️ Escuchar corrección con voz"):
                hablar(correccion, lang='es')

    if st.button("😕 No entendí, explícame con otro método"):
        prompt_otro = f"Eres el profesor de Irvin. Irvin no entendió el tema {tema} de {curso} {programa_elegido} nivel {nivel}. Explícaselo de nuevo