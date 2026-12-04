import streamlit as st
import streamlit.components.v1 as components
import re, base64, asyncio, random, json, os, io, requests
import edge_tts
from groq import Groq
from fpdf import FPDF
import PyPDF2

# ================= CONFIG =================
st.set_page_config(page_title="TUTOR IA", page_icon="🎮", layout="wide")

st.markdown("""
<style>
.stApp { background-color: #0e0e0e; }
h1, h2, h3, p, li, label, span { color: #FFFFFF !important; }
.paso-actual { border: none; padding: 15px; border-radius: 12px; background-color: #1a1a1a; }
.stButton > button, .stButton > button span, .stButton > button * { background-color: #FFD700; color: #000000 !important; font-weight: bold; border-radius: 12px; }
</style>
""", unsafe_allow_html=True)

# ================= GROQ / VOZ =================
VOZ_UNICA = "es-PE-SabinaNeural"
VELOCIDAD = "-5%"
MODELO = "openai/gpt-oss-120b"

def limpiar(texto):
    texto = texto.replace("---"," ").replace("—",", ")
    texto = re.sub(r'\*+', '', texto)
    texto = re.sub(r'#+', '', texto)
    texto = re.sub(r'[_`~>]', '', texto)
    texto = texto.replace('✅','Correcto.').replace('❌','Incorrecto.')
    texto = texto.replace('. ','. ... ').replace('? ','? ... ').replace('! ','! ... ').replace(', ',', ... ')
    return texto.strip()

def limpiar_para_voz(texto):
    texto = texto.replace("\\[","").replace("\\]","").replace("\\(","").replace("\\)","").replace("\\","")
    texto = texto.replace("[","").replace("]","").replace("{","").replace("}","").replace("_","")
    texto = texto.replace("**","").replace("*"," por ").replace("#","").replace("`","")
    texto = texto.replace("sqrt"," raiz cuadrada de ").replace("rightarrow"," entonces ").replace("Rightarrow"," entonces ")
    texto = texto.replace("^2"," al cuadrado ").replace("^3"," al cubo ").replace("^"," elevado a ")
    texto = texto.replace("/"," dividido entre ").replace("+"," mas ").replace("="," es igual a ")
    texto = texto.replace("("," ").replace(")"," ").replace("\n",". ")
    return texto[:1200]

async def _voz(texto):
    c = edge_tts.Communicate(texto, VOZ_UNICA, rate=VELOCIDAD)
    mp3 = b""
    async for chunk in c.stream():
        if chunk["type"] == "audio":
            mp3 += chunk["data"]
    return mp3

def crear_mp3(texto):
    try:
        t = limpiar(limpiar_para_voz(texto))[:3800]
        if not t: return None
        loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
        mp3 = loop.run_until_complete(_voz(t)); loop.close()
        return mp3
    except Exception as e:
        st.error(f"Error de audio: {e}")
        return None

def hablar_auto(texto, key):
    # Solo habla una vez por paso, NO en cada recarga. NO hace scroll.
    if st.session_state.get("ultimo_audio_key") == key:
        return
    st.session_state["ultimo_audio_key"] = key
    mp3 = crear_mp3(texto)
    if mp3:
        b64 = base64.b64encode(mp3).decode()
        st.markdown(f'<audio autoplay controls src="data:audio/mp3;base64,{b64}">', unsafe_allow_html=True)

# ================= GROQ =================
def generar_contenido(API_KEY, curso, nivel, tema, cant):
    try:
        url = "https://api.groq.com/openai/v1/chat/completions"
        head = {"Authorization": "Bearer "+API_KEY, "Content-Type":"application/json"}
        # Pedimos estructura CLARA para poder hacer pasos interactivos
        prompt = f"""Eres tutor experto en {curso} nivel {nivel}.
Crea una clase de {tema} con esta estructura EXACTA, usa ||| para separar:

PASO 1: Explicacion simple con ejemplo. Al final pon una pregunta con 4 alternativas. Formato:
TITULO: ...
EXPLICACION: ...
IMAGEN: Describe que debe ver el alumno (ej: triangulo con base 4 y altura 3)
PREGUNTA: ...
A) ...
B) ...
C) ...
D) ...
CORRECTA: A/B/C/D
PORQUE: Explicacion corta de por que es correcta

Haz 4 pasos asi. Luego 5 ejercicios finales. Explica simple, como profesor humano."""
        data = {"model": MODELO, "messages":[{"role":"system","content":f"Eres tutor experto en {curso}"},{"role":"user","content":prompt}]}
        r = requests.post(url, headers=head, json=data, timeout=60)
        d = r.json()
        if "choices" not in d: return "Error Groq: "+str(d)
        return d["choices"][0]["message"]["content"]
    except Exception as e:
        return f"Error al generar clase: {e}"

def responder_tutor(API_KEY, texto, contenido):
    try:
        url = "https://api.groq.com/openai/v1/chat/completions"
        head = {"Authorization": "Bearer "+API_KEY, "Content-Type":"application/json"}
        msg = f"Eres tutor amable, hablas como profesor humano, corto y claro. Clase: {contenido}. Alumno dice: {texto}. Responde, felicita si acerto, corrige con cariño si fallo y explica por que."
        data = {"model": MODELO, "messages":[{"role":"user","content":msg}]}
        r = requests.post(url, headers=head, json=data, timeout=60)
        d = r.json()
        return d["choices"][0]["message"]["content"] if "choices" in d else "Error Groq"
    except Exception as e:
        return f"Error tutor: {e}"

def voz_a_texto(API_KEY, archivo):
    try:
        with open(archivo,"rb") as f:
            url="https://api.groq.com/openai/v1/audio/transcriptions"
            head={"Authorization":"Bearer "+API_KEY}
            r=requests.post(url, headers=head, files={"file":f}, data={"model":"whisper-large-v3"}, timeout=30)
            return r.json().get("text","")
    except: return ""

# ================= PARSEAR PASOS =================
def parsear_pasos(contenido):
    # Si Groq no devolvio estructura, creamos pasos genericos para que nunca falle
    partes = re.split(r'PASO\s*\d+', contenido, flags=re.I)
    partes = [p.strip() for p in partes if p.strip()]
    pasos=[]
    for i,p in enumerate(partes[:4]):
        # Intentar sacar pregunta y alternativas
        m_preg = re.search(r'PREGUNTA:\s*(.+)', p, re.I)
        m_a = re.search(r'A\)\s*(.+)', p); m_b=re.search(r'B\)\s*(.+)', p)
        m_c = re.search(r'C\)\s*(.+)', p); m_d=re.search(r'D\)\s*(.+)', p)
        m_corr = re.search(r'CORRECTA:\s*([A-D])', p, re.I)
        m_porque = re.search(r'PORQUE:\s*(.+)', p, re.I|re.S)
        m_img = re.search(r'IMAGEN:\s*(.+)', p, re.I)
        if m_preg and m_a:
            pasos.append({
                "titulo": f"Paso {i+1} - {contenido[:40]}",
                "explicacion": p[:800],
                "imagen_desc": m_img.group(1).strip()[:200] if m_img else "Mira la imagen de este paso",
                "pregunta": m_preg.group(1).strip(),
                "opciones": [m_a.group(1).strip(), m_b.group(1).strip() if m_b else "", m_c.group(1).strip() if m_c else "", m_d.group(1).strip() if m_d else ""],
                "correcta": m_corr.group(1).upper() if m_corr else "A",
                "porque": m_porque.group(1).strip()[:500] if m_porque else "Muy bien, esa es la respuesta correcta porque aplicaste bien la formula."
            })
        else:
            # Paso sin pregunta estructurada -> creamos pregunta simple
            pasos.append({
                "titulo": f"Paso {i+1}",
                "explicacion": p[:800],
                "imagen_desc": "Mira la imagen, esta es la parte clave de este paso",
                "pregunta": "¿Entendiste este paso?",
                "opciones": ["Si, lo entendi", "Mas o menos", "No, repitemelo", "Quiero otro ejemplo"],
                "correcta": "A",
                "porque": "Perfecto, si lo entendiste seguimos. Si no, te lo repito con otro ejemplo."
            })
    if not pasos:
        pasos=[{"titulo":"Paso 1","explicacion":contenido[:800],"imagen_desc":"Mira la imagen","pregunta":"¿Entendiste?","opciones":["Si","Mas o menos","No","Otro ejemplo"],"correcta":"A","porque":"Vamos bien."}]
    return pasos

# ================= DIBUJAR IMAGEN POR PASO =================
def dibujar_figura(tema, texto_paso, ruta):
    try:
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6,4))
        ax.set_facecolor("#1a1a1a"); fig.patch.set_facecolor("#1a1a1a")
        ax.set_xlim(0,10); ax.set_ylim(0,6); ax.axis("off")
        # Dibujo simple segun tema
        if "triang" in tema.lower() or "pitag" in tema.lower():
            ax.plot([1,9,1,1],[1,1,5,1], color="#FFD700", linewidth=3)
            ax.text(5,0.3,"Base", color="white", ha="center", fontsize=14)
            ax.text(0.3,3,"Altura", color="white", ha="center", rotation=90, fontsize=14)
            ax.text(5.5,3.5,"Hipotenusa", color="#FFD700", fontsize=12)
        elif "fraccion" in tema.lower():
            import matplotlib.patches as mpatches
            ax.add_patch(mpatches.Circle((5,3),2, fill=False, edgecolor="white", linewidth=3))
            ax.add_patch(mpatches.Wedge((5,3),2,0,90, color="#FFD700"))
            ax.text(5,5.5,"Pizza partida en 4", color="white", ha="center", fontsize=14)
        else:
            ax.text(5,3, texto_paso[:80], color="white", ha="center", va="center", fontsize=13, wrap=True)
            ax.text(5,1.5, tema, color="#FFD700", ha="center", fontsize=16, weight="bold")
        plt.tight_layout(); plt.savefig(ruta, facecolor="#1a1a1a"); plt.close()
    except Exception as e:
        print(e)

# ================= ESTADO / PUNTOS =================
if "puntos" not in st.session_state:
    st.session_state.puntos=0; st.session_state.racha=0; st.session_state.tareas_hechas=0
    st.session_state.historial=[]; st.session_state.paso=0
    st.session_state.esperando_respuesta=False; st.session_state.feedback=""
    st.session_state.clase_activa=False; st.session_state.pasos=[]

def cargar_datos():
    if os.path.exists("datos.json"):
        try:
            with open("datos.json") as f: return json.load(f)
        except: return {}
    return {}
datos_guardados=cargar_datos()

# ================= UI INICIO =================
st.title("🎮 TUTOR IA - APRENDE JUGANDO")
nombre = st.text_input("Como te llamas?", value=datos_guardados.get("nombre",""), placeholder="Escribe tu nombre")
if not nombre: nombre="amigo"
else: st.success("Hola "+nombre)

c1,c2,c3,c4=st.columns(4)
c1.metric("Puntos", st.session_state.puntos); c2.metric("Racha", st.session_state.racha); c3.metric("Tareas", st.session_state.tareas_hechas)
c4.metric("Paso", f"{st.session_state.paso+1} / {len(st.session_state.pasos) if st.session_state.pasos else 0}")

try: API_KEY=st.secrets["GROQ_API_KEY"]
except: API_KEY=""
if not API_KEY: API_KEY=st.sidebar.text_input("Ingresa tu API KEY de Groq", type="password")

curso=st.selectbox("Elige tu curso", ["Matemáticas","Comunicación","Arte y Cultura","Inglés","Competencias Digitales para la Industria","Introducción a las Tecnologías","Física y Química","Programación"])
programa=st.selectbox("Elige tu programa", ["SENATI","SENA","CETPRO","Otro"])
nivel=st.selectbox("Elige tu nivel", ["Basico","Intermedio","Avanzado"])
tema=st.text_input("Que tema quieres aprender hoy?", "Teorema de Pitagoras")
cant=st.slider("Cuantos ejercicios?", 3, 10, 5)

# ================= INICIAR CLASE =================
if st.button("▶ INICIAR CLASE", use_container_width=True):
    if not API_KEY:
        st.warning("Pon tu API KEY primero")
    else:
        with st.spinner("Tu profesor esta preparando la pizarra..."):
            cont=generar_contenido(API_KEY, curso, nivel, tema, cant)
            st.session_state.contenido=cont
            st.session_state.pasos=parsear_pasos(cont)
            st.session_state.paso=0
            st.session_state.esperando_respuesta=False
            st.session_state.feedback=""
            st.session_state.clase_activa=True
            st.session_state.ultimo_audio_key=""
            st.session_state.curso=curso; st.session_state.tema=tema; st.session_state.nivel=nivel
        st.rerun()

# ================= CLASE INTERACTIVA - PROFESOR EN TIEMPO REAL =================
if st.session_state.clase_activa and st.session_state.pasos:
    pasos=st.session_state.pasos
    idx=st.session_state.paso
    paso=pasos[idx]

    st.markdown("---")
    st.subheader(f"{paso['titulo']} - {tema}")

    # 1. IMAGEN QUE COINCIDE CON LA VOZ
    import tempfile
    ruta_img=tempfile.NamedTemporaryFile(delete=False, suffix=".png").name
    dibujar_figura(tema, paso['explicacion'], ruta_img)
    st.image(ruta_img, caption=f"📷 {paso['imagen_desc']}", use_container_width=True)

    # 2. TEXTO DEL PASO
    st.markdown(f"<div class='paso-actual'>{paso['explicacion']}</div>", unsafe_allow_html=True)

    # 3. VOZ DEL PASO - SOLO ESTE PASO, SE PARA EN "TE ESPERO"
    texto_voz = f"{paso['explicacion']}. {paso['pregunta']}. Mira las alternativas. Te espero, piensa bien, cuando tengas tu respuesta, marcala."
    # Solo habla si aun no respondiste este paso
    if not st.session_state.esperando_respuesta and not st.session_state.feedback:
        hablar_auto(texto_voz, key=f"paso_{idx}")
        # Ahora mostramos la pregunta y ESPERAMOS - no avanza sola
        st.session_state.esperando_respuesta=True
        st.rerun()

    # 4. INTERFAZ DE MARCAR ALTERNATIVA - AQUI SE PARA Y TE ESPERA
    if st.session_state.esperando_respuesta and not st.session_state.feedback:
        st.markdown("### ✋ Te espero... Marca tu respuesta")
        st.write(f"**{paso['pregunta']}**")
        letras=["A","B","C","D"]
        opcion = st.radio("Elige la correcta:", [f"{letras[i]} - {paso['opciones'][i]}" for i in range(4)], key=f"resp_{idx}", index=None)
        if st.button("✅ Confirmar mi respuesta", use_container_width=True):
            if opcion is None:
                st.warning("Marca una alternativa primero")
            else:
                elegida=opcion[0]
                correcta=paso['correcta']
                if elegida==correcta:
                    st.session_state.feedback=f"✅ ¡MUY BIEN! Correcto. {paso['porque']}"
                    st.session_state.puntos+=10; st.session_state.racha+=1
                else:
                    st.session_state.feedback=f"❌ Casi, casi. Tu marcaste {elegida}, pero la correcta es {correcta}. {paso['porque']} No te preocupes, asi se aprende."
                    st.session_state.racha=0
                st.session_state.ultimo_audio_key=""  # para que hable el feedback
                st.rerun()

    # 5. FEEDBACK DEL TUTOR + CONTINUAR - EL TUTOR REACCIONA A TU RESPUESTA
    if st.session_state.feedback:
        st.info(st.session_state.feedback)
        hablar_auto(st.session_state.feedback, key=f"feedback_{idx}")
        st.write("---")
        if idx < len(pasos)-1:
            if st.button("➡ Ya entendi, seguir al siguiente paso", use_container_width=True):
                st.session_state.paso+=1
                st.session_state.esperando_respuesta=False
                st.session_state.feedback=""
                st.session_state.ultimo_audio_key=""
                st.rerun()
        else:
            st.success("🎉 Terminaste la clase. Ahora practica, eres un capo.")
            if st.button("🔁 Repetir clase"):
                st.session_state.paso=0; st.session_state.esperando_respuesta=False; st.session_state.feedback=""; st.session_state.ultimo_audio_key=""; st.rerun()

    # 6. HABLA CON TU TUTOR POR VOZ / TEXTO EN CUALQUIER MOMENTO
    st.markdown("---")
    st.subheader("🎤 Habla con tu tutor")
    audio=st.audio_input("Graba tu voz")
    texto=""
    if audio is not None:
        with open("voz.wav","wb") as f: f.write(audio.getbuffer())
        texto=voz_a_texto(API_KEY,"voz.wav")
        st.write("Dijiste: "+texto)
    texto_escrito=st.text_input("O escribelo aqui", key="chat_texto")
    if texto_escrito: texto=texto_escrito
    if texto:
        resp=responder_tutor(API_KEY, texto, st.session_state.get("contenido",""))
        st.write("Tutor: "+resp)
        hablar_auto(resp, key=f"chat_{texto[:20]}")

    # 7. VIDEOS
    st.markdown("---")
    st.subheader("🎬 Videos para entender mejor")
    q1=f"{curso} {tema} explicacion facil {nivel}".replace(" ","+")
    q2=f"{curso} {tema} ejercicios resueltos paso a paso".replace(" ","+")
    st.markdown("**1. Explicacion del tema**")
    components.iframe(f"https://www.youtube.com/embed?listType=search&list={q1}", height=315)
    st.markdown("**2. Ejercicios resueltos**")
    components.iframe(f"https://www.youtube.com/embed?listType=search&list={q2}", height=315)

    # 8. TAREA FINAL
    st.markdown("---")
    st.subheader("📝 Tarea para resolver")
    archivo=st.file_uploader("Sube imagen o PDF", type=["png","jpg","jpeg","pdf"], key="archivo_tarea")
    if archivo is not None:
        if archivo.type=="application/pdf": st.success(f"PDF subido: {archivo.name}")
        else: st.image(archivo, caption=archivo.name, width=300)
    if st.button("Entregar tarea ✅"):
        st.success("¡Tarea entregada! Tu tutor la va a revisar."); st.balloons()
        st.session_state.tareas_hechas+=1