import streamlit as st
import re
from gtts import gTTS
import io
import base64
from groq import Groq
import streamlit.components.v1 as components

st.set_page_config(page_title="TUTOR IA", page_icon="🎓", layout="wide")
MODELO = "openai/gpt-oss-120b"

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

st.title("TUTOR IA - Tu Profesor Personal")
nombre = st.text_input("Como te llamas?", placeholder="Escribe tu nombre aqui...")
if not nombre:
    nombre = "amigo"
    st.info("Escribe tu nombre arriba para que el Tutor te hable con tu nombre.")
else:
    st.success(f"Hola {nombre}, bienvenido a tu Tutor IA.")
st.markdown(f"Hola {nombre}, di HOLA TUTOR y empezamos.")

try:
    API_KEY = st.secrets["GROQ_API_KEY"]
except:
    API_KEY = st.sidebar.text_input("Pega tu llave GROQ aqui:", type="password")
if not API_KEY:
    st.info("Pega tu llave de Groq en la barra de la izquierda.")
    st.stop()

client = Groq(api_key=API_KEY)

components.html(f"""
<div style="background:#111; padding:16px; border-radius:14px; text-align:center; color:white;">
<h3>Tutor Humano - Habla conmigo</h3>
<p id="estado">Aprieta 1 vez PERMITIR y luego solo habla</p>
<button onclick="empezar()" style="padding:12px 22px; font-size:16px; background:#ff4b4b; color:white; border:none; border-radius:12px;">PERMITIR MICROFONO</button>
<button onclick="apagar()" style="padding:12px 18px; font-size:16px; background:#333; color:white; border:1px solid #555; border-radius:12px;">Apagar</button>
<p id="escuchado" style="color:#a0ff9e;"></p>
<p id="tutorDice" style="color:#ffd166;"></p>
</div>
<script>
let rec = null;
let activo = false;
let esperandoEntendio = false;
let esperandoQueParte = false;
let NOMBRE = "{nombre}";
function decir(texto){{
document.getElementById('tutorDice').innerText = 'Tutor: ' + texto;
let voz = new SpeechSynthesisUtterance(texto);
voz.lang = 'es-PE';
voz.rate = 0.95;
speechSynthesis.speak(voz);
}}
function empezar(){{
const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
if(!Speech){{ document.getElementById('estado').innerText = 'Usa Google Chrome'; return; }}
if(rec){{ rec.start(); return; }}
rec = new Speech();
rec.lang = 'es-PE';
rec.continuous = true;
rec.interimResults = false;
rec.onresult = function(e){{
let texto = '';
for(let i=0; i<e.results.length; i++){{ texto += e.results[i][0].transcript + ' '; }}
texto = texto.toLowerCase().trim();
document.getElementById('escuchado').innerText = 'Tu dijiste: ' + texto;
if(texto.includes('apaga') || texto.includes('apagate') || texto.includes('duerme')){{
decir('Ya me apago, ' + NOMBRE + '. Cuando me necesites, di Hola Tutor. Chao.');
setTimeout(()=>{{ apagar(); }}, 1500);
return;
}}
if(texto.includes('hola tutor')){{
activo = true;
document.getElementById('estado').innerText = 'DESPIERTO - Te estoy escuchando';
decir('Hola ' + NOMBRE + ', ya desperte. Elige tu curso y aprieta Iniciar Clase.');
return;
}}
if(!activo) return;
if(esperandoEntendio){{
if(texto.includes('si entendi') || texto.includes('entendi') || texto.includes('todo claro')){{
esperandoEntendio = false;
decir('Excelente, ' + NOMBRE + '! Ahora vamos a los 10 ejercicios, tu puedes.');
}} else if(texto.includes('no entendi') || texto.includes('no') || texto.includes('mas o menos')){{
esperandoEntendio = false;
esperandoQueParte = true;
decir('Tranquilo, ' + NOMBRE + ', es normal. Dime, que parte no entendiste?');
}}
return;
}}
if(esperandoQueParte){{
esperandoQueParte = false;
decir('Ya te entendi. No entendiste ' + texto + '. Te lo explico de nuevo mas despacito. Abajo aprieta No entendi.');
return;
}}
}};
rec.onend = function(){{ try{{ rec.start(); }}catch(e){{}} }};
rec.start();
document.getElementById('estado').innerText = 'Escuchando... Di HOLA TUTOR para despertar';
}}
function apagar(){{
activo = false;
esperandoEntendio = false;
esperandoQueParte = false;
if(rec){{ try{{ rec.stop(); }}catch(e){{}} }}
document.getElementById('estado').innerText = 'APAGADO - Di HOLA TUTOR para despertar';
document.getElementById('escuchado').innerText = '';
}}
</script>
""", height=230)

st.info("Como se usa: Escribe tu nombre, aprieta PERMITIR, di HOLA TUTOR")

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

if st.button("Iniciar Clase Extensa", type="primary"):
    if not tema:
        st.warning(f"Escribe primero el tema, {nombre}.")
        st.stop()
    if curso == "Inglés":
        idioma_extra = "Si el curso es Ingles, explica primero en INGLES y luego en ESPANOL frase por frase, bilingue."
    else:
        idioma_extra = "Todo en ESPANOL, nunca en ingles."
    if curso == "Programación":
        extra_prog = f"Curso de Programacion, lenguaje: {programa_elegido}. Muestra codigo real que si funciona, con comentarios linea por linea."
    else:
        extra_prog = ""
    prompt = f"Eres un profesor paciente. Eres el profesor de {nombre}. {idioma_extra} {extra_prog} Curso: {curso} - Programa: {programa_elegido} - Nivel: {nivel} - Tema: {tema} - Estudiante: {nombre} Genera una clase extensa sin asteriscos: PARTE 1 EXPLICACION despacito paso a paso. PARTE 2 EJEMPLOS 3 a 5 ejemplos del mas facil al mas dificil. PARTE 3 EJERCICIOS Crea 10 ejercicios. Si es Programacion: 5 para completar codigo y 5 para corregir errores. No des las respuestas."
    with st.spinner("Tu tutor esta preparando tu clase..."):
        resp = client.chat.completions.create(model=MODELO, messages=[{"role": "user", "content": prompt}], temperature=0.7, max_tokens=4000)
        st.session_state.clase = resp.choices[0].message.content

if "clase" in st.session_state:
    st.markdown("---")
    st.subheader(f"Clase: {curso} - {programa_elegido} - {nivel} - {tema}")
    st.write(st.session_state.clase)
    if st.button("Escuchar clase con voz"):
        hablar(st.session_state.clase, lang='es')
    st.markdown("### Conversacion con el Tutor")
    if st.button("Tutor, preguntame si entendi", type="primary"):
        hablar(f"{nombre}, ya termine la clase. Dime con tu voz, me entendiste o no me entendiste?")
        st.success("El Tutor ya te pregunto con voz. Respondele: SI ENTENDI o NO ENTENDI")
    st.markdown("---")
    st.subheader("Ahora tu: 10 Ejercicios")
    respuestas = []
    for i in range(1, 11):
        if curso == "Programación":
            r = st.text_area(f"Ejercicio {i} - Tu respuesta / tu codigo:", key=f"resp_{i}", height=70)
        else:
            r = st.text_input(f"Ejercicio {i} - Tu respuesta:", key=f"resp_{i}")
        respuestas.append(r)
    if st.button("Revisar mis 10 ejercicios", type="primary"):
        texto_respuestas = ""
        for idx, r in enumerate(respuestas, start=1):
            texto_respuestas += f"Ejercicio {idx}: {r if r else 'No respondio'} \n"
        prompt_eval = f"Eres el profesor de {nombre}, paciente, sin asteriscos. Curso: {curso} - Programa: {programa_elegido} - Nivel: {nivel} - Tema: {tema} Clase: {st.session_state.clase} Respuestas de {nombre}: {texto_respuestas} Evalua los 10 uno por uno, di BIEN o MAL, dale nota X de 10, explica el error y como se hace bien. Si es programacion muestra codigo corregido."
        with st.spinner("Revisando..."):
            resp2 = client.chat.completions.create(model=MODELO, messages=[{"role": "user", "content": prompt_eval}], temperature=0.6, max_tokens=4000)
            correccion = resp2.choices[0].message.content
            st.subheader("Resultado de tu Tutor")
            st.write(correccion)
            if st.button("Escuchar correccion con voz"):
                hablar(correccion, lang='es')
    if st.button("No entendi, explicame con otro metodo"):
        prompt_otro = f"Eres el profesor de {nombre}. {nombre} no entendio el tema {tema} de {curso} {programa_elegido} nivel {nivel}. Explicaselo de nuevo con OTRO metodo, con un ejemplo de la vida real, despacito, paso a paso. Si es programacion, con otro ejemplo de codigo mas facil. Sin asteriscos."
        resp3 = client.chat.completions.create(model=MODELO, messages=[{"role": "user", "content": prompt_otro}], temperature=0.7, max_tokens=2000)
        otra = resp3.choices[0].message.content
        st.write(otra)
        hablar(otra, lang='es')