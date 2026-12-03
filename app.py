import streamlit as st
import streamlit.components.v1 as components
import re
from gtts import gTTS
import io

st.set_page_config(page_title="Tutor IA", page_icon="🎓")
st.title("🎓 Mi Tutor IA")
st.write("Solo di **Hola Tutor** y yo te respondo con voz")

# ======================================================
# 0. REGLA AUTOMATICA DE IDIOMA
# Si es Inglés = Bilingüe | Si es otro curso = Solo Español
# ======================================================
def es_curso_ingles(texto):
    texto = texto.lower()
    palabras_ingles = ["ingles", "inglés", "english", "verb", "present", "past", "pronunci", "vocabulary", "grammar"]
    return any(p in texto for p in palabras_ingles)

# ======================================================
# 1. CURSOS
# ======================================================
CLASES = {
    "🟢 Inglés Principiante - Verb to be": [
        ("Hello Irvin, welcome to your English class.", "Hola Irvin, bienvenido a tu clase de inglés."),
        ("Today we are going to learn the verb to be.", "Hoy vamos a aprender el verbo to be."),
        ("I am Irvin. I am happy.", "Yo soy Irvin. Yo estoy feliz."),
        ("You are my friend. You are smart.", "Tú eres mi amigo. Tú eres inteligente."),
        ("He is a teacher. She is a student.", "Él es un profesor. Ella es una estudiante."),
        ("Now repeat with me: I am happy.", "Ahora repite conmigo: I am happy."),
    ],
    "🟢 Inglés Principiante - Presentaciones": [
        ("Hello, my name is Irvin. Nice to meet you.", "Hola, mi nombre es Irvin. Mucho gusto."),
        ("Where are you from? I am from Peru.", "¿De dónde eres? Yo soy de Perú."),
        ("How are you today? I am great, thank you.", "¿Cómo estás hoy? Estoy genial, gracias."),
    ],
    "🟡 Inglés Intermedio - Rutinas Diarias": [
        ("Every morning, I wake up at six o'clock.", "Cada mañana, me levanto a las seis en punto."),
        ("Then, I brush my teeth and have breakfast.", "Luego, me cepillo los dientes y desayuno."),
        ("In the evening, I study English for one hour.", "En la noche, estudio inglés por una hora."),
    ],
    "🔴 Inglés Avanzado - Entrevista de Trabajo": [
        ("Tell me about yourself and your experience.", "Háblame de ti y de tu experiencia."),
        ("I have three years of experience in sales.", "Tengo tres años de experiencia en ventas."),
        ("My biggest strength is communication.", "Mi mayor fortaleza es la comunicación."),
    ],
    "📐 Matemáticas - Proporciones": [
        ("Hoy vamos a aprender proporciones.", "Hoy vamos a aprender proporciones."),
        ("Si 2 lapiceros cuestan 4 soles, 4 lapiceros cuestan 8 soles.", "Si 2 lapiceros cuestan 4 soles, 4 lapiceros cuestan 8 soles."),
        ("Para resolver, multiplicamos en cruz.", "Para resolver, multiplicamos en cruz."),
        ("Si 3 cuadernos cuestan 9 soles, ¿cuánto cuestan 6 cuadernos? Respuesta: 18 soles.", "Si 3 cuadernos cuestan 9 soles, ¿cuánto cuestan 6 cuadernos? Respuesta: 18 soles."),
    ],
    "📐 Matemáticas - Fracciones": [
        ("Hoy vamos a aprender fracciones.", "Hoy vamos a aprender fracciones."),
        ("Una fracción es una parte de un todo. Ejemplo: la mitad de una pizza.",