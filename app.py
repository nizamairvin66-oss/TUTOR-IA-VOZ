import streamlit as st
import streamlit.components.v1 as components
import re
from gtts import gTTS
import io

st.set_page_config(page_title="Tutor IA - Inglés", page_icon="🎓")
st.title("🎓 Mi Tutor IA de Inglés")
st.write("Solo di **Hola Tutor** y yo te respondo con voz")

# ======================================================
# 1. MICROFONO + VOZ DEL TUTOR - RESPONDE HABLANDO
# ======================================================
components.html("""
<script>
let rec; let escuchando = false;

function hablarTutor(texto, idioma) {
  // Para el reconocimiento mientras habla, para que no se confunda
  try { if(rec) rec.stop(); } catch(e){}
  window.speechSynthesis.cancel();
  let voz = new SpeechSynthesisUtterance(texto);
  voz.lang = idioma || 'es-ES';
  voz.rate = 0.95;
  voz.pitch = 1;
  // Cuando termina de hablar, vuelve a escuchar
  voz.onend = () => { setTimeout(()=>{ try{ rec.start(); }catch(e){} }, 300); };
  window.speechSynthesis.speak(voz);
}

function hablarTutorDoble() {
  // Primero en Español, luego en Inglés
  hablarTutor("Hola Irvin, te escucho. ¿Qué quieres aprender hoy?", "es-ES");
  setTimeout(() => {
    hablarTutor("Hello Irvin, I am listening. What do you want to learn today?", "en-US");
  }, 4000);
}

function activarEscucha() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { document.getElementById("aviso").innerHTML = "⚠️ Usa Google Chrome"; return; }
  if (escuchando) return;
  escuchando = true;
  rec = new SR(); rec.lang = 'es-ES'; rec.continuous = true; rec.interimResults = false;
  rec.onresult = (e) => {
    let texto = e.results[e.results.length-1][0].transcript.toLowerCase();
    if (texto.includes("hola tutor")) {
      document.getElementById("aviso").innerHTML = "<h2 style='color:green'>✅ HOLA IRVIN, TE ESCUCHO...</h2>";
      // 🔥 AQUÍ EL TUTOR RESPONDE CON VOZ
      hablarTutorDoble();
      setTimeout(() => {
        let botones = window.parent.document.querySelectorAll('button');
        botones.forEach(b => { if(b.innerText.includes('Iniciar Clase')) b.click(); });
      }, 8000);
    }
  };
  rec.onend = () => { if(escuchando) { try{ rec.start(); }catch(e){} } };
  try{ rec.start(); }catch(e){}
  document.getElementById("aviso").innerHTML = "<b>🎤 Estoy escuchando... Di: Hola Tutor</b>";
}

// SE ACTIVA SOLO AL ENTRAR
window.addEventListener('load', () => { setTimeout(()=>{ activarEscucha(); }, 1000); });
document.addEventListener('click', () => { if(!escuchando) activarEscucha(); });

function hablarAhora() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  let r2 = new SR(); r2.lang = 'es-ES';
  r2.onresult = (e) => {
    let t = e.results[0][0].transcript;
    document.getElementById("aviso").innerHTML = "<b>Escuche: " + t + "</b>";
    hablarTutor("Te escuché, dijiste: " + t, "es-ES");
  };
  r2.start(); document.getElementById("aviso").innerHTML = "<b>🎤 Habla ahora...</b>";
}

function probarVoz() {
  hablarTutorDoble();
}
</script>

<button onclick="activarEscucha()" style="padding:12px 18px; font-size:17px; background:#4285F4; color:white; border:none; border-radius:10px; margin-right:10px;">🎤 Activar escucha: Hola Tutor</button>
<button onclick="hablarAhora()" style="padding:12px 18px; font-size:17px; background:#34A853; color:white; border:none; border-radius:10px;">🗣️ Hablar ahora</button>
<br><br>
<button onclick="probarVoz()" style="padding:12px 18px; font-size:17px; background:#FF6D00; color:white; border:none; border-radius:10px;">🔊 Probar voz del tutor</button>
<div id="aviso" style="margin-top:12px; font-size:17px; background:#E8F0FE; padding:10px; border-radius:10px;">⏳ Encendiendo micrófono automático...</div>
""", height=190)

# ======================================================
# 2. LIMPIAR TEXTO - SIN ASTERISCO
# ======================================================
def limpiar_para_voz(texto):
    texto = texto.replace("**","").replace("*","").replace("#","").replace("_","").replace("`","").replace(">","")
    texto = re.sub(r'\[.*?\]\(.*?\)', '', texto)
    texto = re.sub(r'\s+', ' ', texto)
    return texto.strip()

def texto_a_audio(texto, lang='es'):
    texto_limpio = limpiar_para_voz(texto)
    if not texto_limpio: texto_limpio = "Hola"
    tts = gTTS(text=texto_limpio, lang=lang, slow=False)
    buf = io.BytesIO(); tts.write_to_fp(buf); buf.seek(0)
    return buf

# ======================================================
# 3. CLASES BILINGUES
# ======================================================
CLASES = {
    "🟢 Principiante - Verb to be": [
        ("Hello Irvin, welcome to your English class.", "Hola Irvin, bienvenido a tu clase de inglés."),
        ("Today we are going to learn the verb to be.", "Hoy vamos a aprender el verbo to be."),
        ("I am Irvin. I am happy.", "Yo soy Irvin. Yo estoy feliz."),
        ("You are my friend. You are smart.", "Tú eres mi amigo. Tú eres inteligente."),
        ("He is a teacher. She is a student.", "Él es un profesor. Ella es una estudiante."),
        ("Now repeat with me: I am happy.", "Ahora repite conmigo: I am happy."),
        ("Very good! You are learning fast.", "¡Muy bien! Estás aprendiendo rápido."),
    ],
    "🟢 Principiante - Presentaciones": [
        ("Hello, my name is Irvin. Nice to meet you.", "Hola, mi nombre es Irvin. Mucho gusto."),
        ("Where are you from? I am from Peru.", "¿De dónde eres? Yo soy de Perú."),
        ("How are you today? I am great, thank you.", "¿Cómo estás hoy? Estoy genial, gracias."),
    ],
    "🟡 Intermedio - Rutinas Diarias": [
        ("Every morning, I wake up at six o'clock.", "Cada mañana, me levanto a las seis en punto."),
        ("Then, I brush my teeth and have breakfast.", "Luego, me cepillo los dientes y desayuno."),
        ("In the evening, I study English for one hour.", "En la noche, estudio inglés por una hora."),
    ],
    "🔴 Avanzado - Entrevista de Trabajo": [
        ("Tell me about yourself and your experience.", "Háblame de ti y de tu experiencia."),
        ("I have three years of experience in sales.", "Tengo tres años de experiencia en ventas."),
        ("My biggest strength is communication.", "Mi mayor fortaleza es la comunicación."),
    ],
}

# ======================================================
# 4. APP
# ======================================================
st.divider()
nivel = st.selectbox("📊 Elige tu nivel y tema", list(CLASES.keys()))
tema_libre = st.text_input("✍️ O escribe un tema libre", "")

if st.button("▶️ Iniciar Clase"):
    st.session_state.paso = 0
    if tema_libre:
        st.session_state.clase_actual = [
            (f"Hello Irvin, today we are going to learn about {tema_libre}.", f"Hola Irvin, hoy vamos a aprender sobre {tema_libre}."),
            ("Let us go step by step, with easy examples.", "Vamos paso a paso, con ejemplos fáciles."),
            ("Now, repeat with me and practice.", "Ahora, repite conmigo y practica."),
            ("Very good! You are doing great.", "¡Muy bien! Lo estás haciendo genial."),
        ]
        st.session_state.titulo_clase = tema_libre
    else:
        st.session_state.clase_actual = CLASES[nivel]
        st.session_state.titulo_clase = nivel

if "clase_actual" in st.session_state:
    clase = st.session_state.clase_actual
    paso = st.session_state.get("paso", 0)
    st.subheader(f"📚 Clase: {st.session_state.get('titulo_clase','')}")
    st.progress((paso / len(clase)) if len(clase)>0 else 0)
    if paso < len(clase):
        ingles, espanol = clase[paso]
        st.markdown(f"### Paso {paso+1} de {len(clase)}")
        st.markdown(f"🇺🇸 **English:** {ingles}")
        st.markdown(f"🇪🇸 **Español:** {espanol}")
        col1, col2 = st.columns(2)
        with col1:
            st.write("🔊 Escuchar en inglés")
            st.audio(texto_a_audio(ingles, lang='en'), format="audio/mp3")
        with col2:
            st.write("🔊 Escuchar en español")
            st.audio(texto_a_audio(espanol, lang='es'), format="audio/mp3")
        st.info("🎤 Repite en voz alta en inglés, luego aprieta Siguiente")
        if st.button("➡️ Siguiente frase"):
            st.session_state.paso += 1
            st.rerun()
    else:
        st.success("🎉 ¡Felicidades Irvin! Terminaste la clase. You did it!")
        st.balloons()
        if st.button("🔄 Repetir clase"):
            st.session_state.paso = 0
            st.rerun()