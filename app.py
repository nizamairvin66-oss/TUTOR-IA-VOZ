import streamlit as st
import streamlit.components.v1 as components
import re
from gtts import gTTS
import io

st.set_page_config(page_title="Tutor IA", page_icon="🎓")
st.title("🎓 Mi Tutor IA")
st.write("Di **Hola Tutor** o aprieta Hablar ahora")

# --- MICROFONO HOLA TUTOR ---
components.html("""
<script>
let rec;
let escuchando = false;
function activarEscucha() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { alert("Usa Chrome"); return; }
  if (escuchando) return;
  escuchando = true;
  rec = new SR();
  rec.lang = 'es-ES';
  rec.continuous = true;
  rec.interimResults = false;
  rec.onresult = (e) => {
    let texto = e.results[e.results.length-1][0].transcript.toLowerCase();
    if (texto.includes("hola tutor")) {
      let sonido = new Audio("https://actions.google.com/sounds/v1/alarms/beep_short.ogg");
      sonido.play();
      document.getElementById("aviso").innerHTML = "<h2 style='color:green'>✅ HOLA IRVIN, TE ESCUCHO... DIME TU TEMA</h2>";
      setTimeout(() => {
        let botones = window.parent.document.querySelectorAll('button');
        botones.forEach(b => { if(b.innerText.includes('Iniciar Clase')) b.click(); });
      }, 500);
    }
  };
  rec.onend = () => { if(escuchando) rec.start(); };
  rec.start();
  document.getElementById("aviso").innerHTML = "<b>🎤 Escucha activa... Di: Hola Tutor</b>";
}
function hablarAhora() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  let r2 = new SR();
  r2.lang = 'es-ES';
  r2.onresult = (e) => {
    let texto = e.results[0][0].transcript;
    document.getElementById("aviso").innerHTML = "<b>Escuche: " + texto + "</b>";
  };
  r2.start();
  document.getElementById("aviso").innerHTML = "<b>🎤 Habla ahora...</b>";
}
</script>
<button onclick="activarEscucha()" style="padding:12px 18px; font-size:17px; background:#4285F4; color:white; border:none; border-radius:10px; margin-right:10px;">🎤 Activar escucha: Hola Tutor</button>
<button onclick="hablarAhora()" style="padding:12px 18px; font-size:17px; background:#34A853; color:white; border:none; border-radius:10px;">🗣️ Hablar ahora</button>
<div id="aviso" style="margin-top:12px; font-size:17px;"></div>
""", height=130)
# --- FIN MICROFONO ---

# --- LIMPIAR TEXTO PARA QUE NO DIGA ASTERISCO ---
def limpiar_para_voz(texto):
    texto = texto.replace("**", "")
    texto = texto.replace("*", "")
    texto = texto.replace("#", "")
    texto = texto.replace("_", "")
    texto = texto.replace("`", "")
    texto = texto.replace(">", "")
    texto = re.sub(r'\[.*?\]\(.*?\)', '', texto)
    texto = re.sub(r'\s+', ' ', texto)
    return texto.strip()

def texto_a_audio(texto):
    texto_limpio = limpiar_para_voz(texto)
    tts = gTTS(text=texto_limpio, lang='es', slow=False)
    buf = io.BytesIO()
    tts.write_to_fp(buf)
    buf.seek(0)
    return buf
# --- FIN LIMPIAR ---

# --- LECCIONES ---
LECCIONES = {
    "Verb to be": """
    Hola Irvin, hoy vamos a aprender el Verb to be.
    Paso 1. El verbo To be significa ser o estar.
    Paso 2. Usamos I am para yo soy. Ejemplo: I am Irvin.
    Paso 3. Usamos You are para tú eres. Ejemplo: You are my friend.
    Paso 4. Usamos He is, She is para él es, ella es. Ejemplo: He is happy.
    Paso 5. Usamos We are, They are para nosotros somos, ellos son.
    Practica conmigo: Repite, I am happy. Muy bien.
    """,
    "Proporciones": """
    Hola Irvin, hoy vamos a aprender proporciones.
    Paso 1. Una proporción es cuando dos razones son iguales.
    Paso 2. Ejemplo: Si 2 lapiceros cuestan 4 soles, 4 lapiceros cuestan 8 soles.
    Paso 3. Para resolver, multiplicamos en cruz.
    Paso 4. Practica: Si 3 cuadernos cuestan 9 soles, ¿cuánto cuestan 6 cuadernos? Respuesta: 18 soles.
    Muy bien, ya entendiste proporciones.
    """,
    "Present Simple": """
    Hola Irvin, hoy vamos a aprender Present Simple.
    Paso 1. Lo usamos para rutinas. Ejemplo: I study every day.
    Paso 2. Con he, she, it le agregamos s. Ejemplo: He studies.
    Paso 3. Para preguntar usamos Do y Does. Ejemplo: Do you study?
    Practica: Repite, I play soccer every day.
    """
}

# --- APP ---
tema = st.selectbox("¿Qué quieres aprender hoy?", list(LECCIONES.keys()))
tema_escrito = st.text_input("O escribe tu tema aquí", "")

if st.button("▶️ Iniciar Clase"):
    if tema_escrito:
        texto_clase = f"Hola Irvin, hoy vamos a aprender {tema_escrito}. Paso 1. Vamos paso a paso. Paso 2. Te explico con ejemplos fáciles. Paso 3. Practicamos juntos. Muy bien, sigue así."
    else:
        texto_clase = LECCIONES[tema]

    st.subheader(f"📚 Clase: {tema_escrito if tema_escrito else tema}")
    st.write(texto_clase)

    with st.spinner("🎤 Preparando la voz de tu tutor..."):
        audio = texto_a_audio(texto_clase)
        st.audio(audio, format="audio/mp3")

    st.success("✅ Listo Irvin, ya puedes escuchar tu clase sin asteriscos")