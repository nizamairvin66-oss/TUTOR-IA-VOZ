import streamlit as st
from gtts import gTTS
import io

st.set_page_config(page_title="TUTOR IA - APRENDE JUGANDO", layout="centered")

# LETRAS AMARILLAS - SIN CODIGO DE SALTO, POR ESO YA NO TE MUEVE
st.markdown("""
<style>
.stApp { background-color: #0e0e0e; }
h1, h2, h3 { color: #FFFFFF !important; }
p, li, label, span { color: #FFFFFF !important; font-size: 18px; }
.stButton > button, .stButton > button span, .stButton > button * { background-color: #FFD700; color: #000000 !important; font-weight: bold; border-radius: 12px; }
.paso-actual { border: none; padding: 15px; border-radius: 12px; background-color: #1a1a1a; }
</style>
""", unsafe_allow_html=True)

if "clase_activa" not in st.session_state:
    st.session_state.clase_activa = False
if "paso_actual" not in st.session_state:
    st.session_state.paso_actual = 0
if "fase" not in st.session_state:
    st.session_state.fase = "inicio"  # inicio / esperando_imagen / pregunta
if "audio_paso" not in st.session_state:
    st.session_state.audio_paso = None
if "puntos" not in st.session_state:
    st.session_state.puntos = 0

def hacer_voz(texto):
    try:
        tts = gTTS(text=texto, lang="es", slow=False)
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)
        return buf.read()
    except:
        return None
pasos_clase = [
    {
        "titulo": "Paso 1 - Qué es el Teorema de Pitágoras?",
        "texto": "Hola Irvin. Hoy vamos a aprender el Teorema de Pitágoras desde cero. En un triángulo rectángulo, el lado más largo se llama hipotenusa. La regla es: hipotenusa al cuadrado es igual a cateto al cuadrado más cateto al cuadrado.",
        "pregunta": "¿Qué es la hipotenusa?",
        "opciones": ["El lado más largo", "El lado más corto", "No sé"],
        "correcta": "El lado más largo",
        "tiene_imagen": False
    },
    {
        "titulo": "Paso 2 - Ejemplo fácil 3, 4 y 5",
        "texto": "Mira este ejemplo. Si un cateto mide 3 y el otro mide 4. 3 al cuadrado es 9. 4 al cuadrado es 16. 9 más 16 es 25. La raíz de 25 es 5. Entonces la hipotenusa mide 5.",
        "pregunta": "Si los catetos son 3 y 4, ¿cuánto mide la hipotenusa?",
        "opciones": ["5", "7", "9"],
        "correcta": "5",
        "tiene_imagen": False
    },
    {
        "titulo": "Paso 3 - Observa la imagen",
        "texto": "Ahora observa la imagen. Fíjate bien en el triángulo. El ángulo de 90 grados está marcado con un cuadradito. Tómate tu tiempo, yo te espero aquí y no sigo hasta que tú me digas.",
        "pregunta": "¿Dónde está el ángulo de 90 grados?",
        "opciones": ["En la esquina marcada", "En la hipotenusa", "No lo vi"],
        "correcta": "En la esquina marcada",
        "tiene_imagen": True
    },
    {
        "titulo": "Paso 4 - Tú lo resuelves",
        "texto": "Ahora te toca a ti. Si un cateto mide 6 y el otro mide 8, ¿cuánto mide la hipotenusa? Piensa: 6 al cuadrado es 36, 8 al cuadrado es 64, sumados son 100.",
        "pregunta": "Si los catetos son 6 y 8, ¿cuánto es la hipotenusa?",
        "opciones": ["10", "12", "14"],
        "correcta": "10",
        "tiene_imagen": False
    },
]

videos = [
    "https://www.youtube.com/watch?v=xJWjcqHXI2s",
    "https://www.youtube.com/watch?v=21lXVIjCUio",
    "https://www.youtube.com/watch?v=R2ODVuqD-6A",
]

st.title("TUTOR IA - APRENDE JUGANDO")
st.write("Hola Irvin")
st.write(f"Puntos: {st.session_state.puntos}")

tema = st.text_input("¿Qué tema quieres aprender hoy?", value="Teorema de Pitágoras")
curso = st.selectbox("Elige tu curso", ["Matemáticas", "Comunicación", "Ciencia"])

# TU PEDIDO 1: VOZ NI BIEN LE DAS INICIAR
if st.button("Iniciar Clase"):
    st.session_state.clase_activa = True
    st.session_state.paso_actual = 0
    st.session_state.fase = "pregunta"
    # Si el paso 1 tuviera imagen, iría a esperar, pero el 1 no tiene, va directo
    st.session_state.audio_paso = hacer_voz(pasos_clase[0]["texto"])
if st.session_state.clase_activa:
    if st.session_state.paso_actual < len(pasos_clase):
        paso = pasos_clase[st.session_state.paso_actual]

        st.markdown(f'<div class="paso-actual"><h2>{paso["titulo"]}</h2><p>{paso["texto"]}</p></div>', unsafe_allow_html=True)

        if paso["tiene_imagen"]:
            st.image("https://upload.wikimedia.org/wikipedia/commons/d/d2/Pythagorean.svg", caption="Observa este triángulo con calma")

        if st.session_state.audio_paso:
            st.audio(st.session_state.audio_paso, format="audio/mp3", autoplay=True)

        # TU PEDIDO 2 y 3: CUANDO DICE OBSERVA LA IMAGEN, SE QUEDA ESPERANDO
        # No avanza solo, no te regresa al amarillo, espera tu orden
        if paso["tiene_imagen"] and st.session_state.fase == "pregunta":
            st.session_state.fase = "esperando_imagen"

        if st.session_state.fase == "esperando_imagen":
            st.warning("👀 Te estoy esperando. Observa la imagen, no tengo apuro.")
            if st.button("Ya observé la imagen, sigue explicando"):
                st.session_state.fase = "pregunta"
                st.session_state.audio_paso = None
                # Ahora sí muestra la pregunta, no sigue al otro paso solo
        else:
            st.write(f"Pregunta: {paso['pregunta']}")
            respuesta = st.radio("Elige tu respuesta:", paso["opciones"], key=f"resp_{st.session_state.paso_actual}")
            if st.button("Revisar mi respuesta"):
                if respuesta == paso["correcta"]:
                    st.success("¡Muy bien! Correcto.")
                    st.session_state.puntos += 10
                else:
                    st.error("Casi, vuelve a intentar. No pasa nada.")

            if st.button("Continuar al siguiente paso"):
                st.session_state.paso_actual += 1
                st.session_state.fase = "pregunta"
                if st.session_state.paso_actual < len(pasos_clase):
                    st.session_state.audio_paso = hacer_voz(pasos_clase[st.session_state.paso_actual]["texto"])
                else:
                    st.session_state.audio_paso = None
    else:
        st.success("¡Terminaste la clase! Ya eres un capo.")
        st.write("Videos para reforzar:")
        for v in videos:
            st.video(v)
        if st.button("Volver a empezar"):
            st.session_state.clase_activa = False
            st.session_state.paso_actual = 0
            st.session_state.fase = "inicio"
            st.session_state.audio_paso = None