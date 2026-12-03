import streamlit as st
from groq import Groq
from gtts import gTTS
import io

st.set_page_config(page_title="Tutor IA - Irvin", page_icon="🎙️", layout="centered")

st.title("🎙️ Mi Tutor IA")
st.write("Tu profesor que te explica con voz.")

API_KEY = st.secrets.get("GROQ_API_KEY", "PEGA_AQUI_TU_LLAVE_DE_GROQ")

curso = st.selectbox("Elige tu curso:", [
    "Matemáticas", "Comunicación", "Arte y Cultura", "Inglés",
    "Competencias Digitales", "Introducción a las Tecnologías", "Física y Química"
])
nivel = st.selectbox("Elige tu nivel:", [
    "Básico", "Primaria", "Secundaria", "Pre-U", "Universidad"
])
tema = st.text_input("¿Qué tema quieres aprender hoy?", placeholder="Ej: Ecuaciones, Fotosíntesis, Verbo To Be...")

def hablar(texto):
    try:
        tts = gTTS(text=texto, lang='es', slow=False)
        audio = io.BytesIO()
        tts.write_to_fp(audio)
        audio.seek(0)
        st.audio(audio, format="audio/mp3", autoplay=True)
    except:
        st.write("No se pudo generar la voz.")

if "mensajes" not in st.session_state:
    st.session_state.mensajes = []

if st.button("▶️ Iniciar Clase"):
    if not tema:
        st.warning("Primero escribe el tema que quieres aprender.")
    else:
        sistema = f"""
        Eres un profesor. Paciente, claro y a detalle.
        Curso: {curso}
        Nivel: {nivel}
        Tema: {tema}

        REGLAS:
        1. Habla como profesor frente a su alumno. Con respeto y claridad.
        2. Explica paso a paso, a detalle, sin apurar. Un paso, luego pregunta: "¿Hasta aquí me comprendes?"
        3. Si el alumno dice "no entendí", cambia de método, no repitas lo mismo.
           Método 1: Normal paso a paso. Método 2: Más simple. Método 3: Ejemplo de la vida cotidiana. Método 4: Con pregunta para participar. Método 5: Con otro método o truco nuevo.
        4. Si el tema es de universidad, explícalo completo: teoría, fórmula, ejemplo y ejercicio.
        5. Al final pregunta: "¿Lo comprendiste o te lo explico de otra manera?"
        6. Escribe corto, como si estuvieras hablando, no como libro. Frases cortas para que se entienda al escuchar.
        7. Nunca digas que eres IA. Eres su profesor.
        """

        client = Groq(api_key=API_KEY)
        respuesta = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": sistema},
                {"role": "user", "content": f"Empieza la clase de {tema}."}
            ],
            temperature=0.7,
            max_tokens=800
        )
        texto = respuesta.choices[0].message.content
        st.session_state.mensajes.append({"role": "assistant", "content": texto})
        st.session_state.mensajes.append({"role": "system", "content": sistema})

        st.write("🎙️ **Tu profesor está hablando:**")
        hablar(texto)
        with st.expander("Ver lo que dijo el profesor (texto)"):
            st.write(texto)

st.divider()
st.write("### ¿Entendiste? Respóndele al profesor:")
respuesta_alumno = st.text_input("Escribe aquí: 'no entendí', 'más fácil', 'dame un ejemplo', 'ya entendí'...")

if st.button("🎙️ Responder al profesor"):
    if respuesta_alumno and st.session_state.mensajes:
        sistema_guardado = st.session_state.mensajes[-1]["content"] if st.session_state.mensajes[-1]["role"] == "system" else ""
        historial = [{"role": "system", "content": sistema_guardado}]
        for m in st.session_state.mensajes:
            if m["role"] in ["user", "assistant"]:
                historial.append(m)
        historial.append({"role": "user", "content": respuesta_alumno})

        client = Groq(api_key=API_KEY)
        respuesta = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=historial,
            temperature=0.7,
            max_tokens=800
        )
        texto = respuesta.choices[0].message.content
        st.session_state.mensajes.append({"role": "user", "content": respuesta_alumno})
        st.session_state.mensajes.append({"role": "assistant", "content": texto})

        st.write("🎙️ **Tu profesor está hablando:**")
        hablar(texto)
        with st.expander("Ver lo que dijo el profesor (texto)"):
            st.write(texto)

st.caption("Hecho por Irvin | Tutor IA con Voz - De Básico a Universidad")