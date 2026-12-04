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

st.title("🎓 TUTOR IA - Tu Profesor Personal")

nombre = st.text_input("👋 ¿Cómo te llamas?", placeholder="Escribe tu nombre aquí... Ej: Juan, María...")
if not nombre:
    nombre = "amigo"
    st.info("Escribe tu nombre arriba para que el Tutor te hable con tu nombre.")
else:
    st.success(f"Hola {nombre}, bienvenido a tu Tutor IA.")

st.markdown(f"**Hola {nombre}, di HOLA TUTOR y empezamos.**")

try:
    API_KEY = st.secrets["GROQ_API_KEY"]
except:
    API_KEY = st.sidebar.text_input("🔑 Pega tu llave GROQ aquí:", type="password")

if not API_KEY:
    st.info("👆 Pega tu llave de Groq en la barra de la izquierda para activar el Tutor.")
    st.stop()

client = Groq(api_key=API_KEY)

components.html(f"""
<div style="background:#111; padding:16px; border-radius:14px; text-align:center; color:white; font-family:sans-serif;">
  <h3 style="margin:0;">🎤 Tutor Humano - Habla conmigo</h3>
  <p id="estado" style="font-size:16px;">Aprieta 1 vez PERMITIR y luego solo habla</p>
  <button onclick="empezar()" style="padding:12px 22px; font-size:16px; background:#ff4b4b; color:white; border:none; border-radius:12px; cursor:pointer;">🎙️ PERMITIR MICRÓFONO</button>
  <button onclick="apagar()" style="padding:12px 18px; font-size:16px; background:#333; color:white; border:1px solid #555; border-radius:12px; cursor:pointer; margin-left:8px;">🔴 Apagar</button>
  <p id="escuchado" style="margin-top:12px; color:#a0ff9e; font-size:15px;"></p>
  <p id="tutorDice" style="color:#ffd166; font-size:15px;"></p>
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
  if(!Speech){{ document.getElementById('estado').innerText = 'Usa Google Chrome en tu celular'; return; }}
  if(rec){{ rec.start(); return; }}
  rec = new Speech();
  rec.lang = 'es-PE';
  rec.continuous = true;
  rec.interimResults = false;
  rec.onresult = function(e){{
    let texto = '';
    for(let i=0; i<e.results.length; i++){{ texto += e.results[i][0].transcript + ' '; }}
    texto = texto.toLowerCase().trim();
    document.getElementById('escuchado').innerText = 'Tú dijiste: ' + texto;
    if(texto.includes('apaga') || texto.includes('apagate') || texto.includes('duerme') || texto.includes('apaga tutor')){{
      decir('Ya me apago, ' + NOMBRE + '. Cuando me necesites, di Hola Tutor. Chao.');
      setTimeout(()=>{{ apagar(); }}, 1500);
      return;
    }}
    if(texto.includes('hola tutor')){{
      activo = true;
      document.getElementById('estado').innerText = '🟢 DESPIERTO - Te estoy escuchando';
      decir('Hola ' + NOMBRE + ', ya desperté. Elige tu curso y aprieta Iniciar Clase. Cuando termine, yo mismo te voy a preguntar si me entendiste.');
      return;
    }}
    if(!activo) return;
    if(esperandoEntendio){{
      if(texto.includes('si entendi') || texto.includes('sí entendí') || texto.includes('si entendí') || texto.includes('entendi') || texto.includes('todo claro')){{
        esperandoEntendio = false;
        decir('Excelente, ' + NOMBRE + '! Sabía que lo ibas a entender. Ahora vamos a los 10 ejercicios, tú puedes.');
      }} else if(texto.includes('no entendi') || texto.includes('no entendí') || texto.includes('no') || texto.includes('mas o menos')){{
        esperandoEntendio = false;
        esperandoQueParte = true;
        decir('Tranquilo, ' + NOMBRE + ', es normal. Dime, ¿qué parte no entendiste? ¿El inicio, el ejemplo, o el final?');
      }}
      return;
    }}
    if(esperandoQueParte){{
      esperandoQueParte = false;
      document.getElementById('escuchado').innerText = 'No entendiste: ' + texto;
      decir('Ya, ya te entendí. No entendiste ' + texto + '. Te lo voy a explicar de nuevo con otro ejemplo, más despacito. Abajo aprieta el botón No entendí y te lo explico.');
      return;
    }}
  }};
  rec.onend = function(){{ try{{ rec.start(); }}catch(e){{}} }};
  rec.start();
  document.getElementById('estado').innerText = '🟡 Escuchando en fondo... Di HOLA TUTOR para despertar';
}}
function apagar(){{
  activo = false;
  esperandoEntendio = false;
  esperandoQueParte = false;
  if(rec){{ try{{ rec.stop(); }}catch(e){{}} }}
  document.getElementById('estado').innerText = '🔴 APAGADO - Di HOLA TUTOR para despertar';
  document.getElementById('escuchado').innerText = '';
}}
</script>
""", height=230)

st.info(f"💡 Cómo se usa: 1) Escribe tu nombre