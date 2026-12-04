import streamlit as st
import streamlit.components.v1 as components
import re, base64, asyncio, json, os, requests, tempfile
import edge_tts
from fpdf import FPDF

st.set_page_config(page_title="TUTOR IA", page_icon="🎮", layout="wide")

st.markdown("""
<style>
.stApp { background-color: #0e0e0e; }
h1, h2, h3, p, li, label, span { color: #FFFFFF !important; }
.paso-actual { border: none; padding: 15px; border-radius: 12px; background-color: #1a1a1a; }
.stButton > button, .stButton > button span, .stButton > button * { background-color: #FFD700; color: #000000 !important; font-weight: bold; border-radius: 12px; }
iframe { border-radius: 12px; }
</style>
""", unsafe_allow_html=True)

VOZ_UNICA = "es-PE-SabinaNeural"
VELOCIDAD = "-5%"
MODELO = "openai/gpt-oss-120b"

def cargar_datos():
    if os.path.exists("datos.json"):
        try:
            with open("datos.json") as f: return json.load(f)
        except: return {}
    return {}

datos_guardados = cargar_datos()

if "puntos" not in st.session_state:
    st.session_state.puntos = datos_guardados.get("puntos", 0)
    st.session_state.racha = datos_guardados.get("racha", 0)
    st.session_state.tareas_hechas = datos_guardados.get("tareas", 0)
    st.session_state.paso = 0
    st.session_state.esperando_respuesta = False
    st.session_state.feedback = ""
    st.session_state.clase_activa = False
    st.session_state.pasos = []
    st.session_state.ultimo_audio_key = ""
    st.session_state.video_id = ""
# ===== VOZ COMPLETA DE INICIO A FIN - NO SE CORTA =====
def limpiar(texto):
    texto = str(texto)
    texto = texto.replace("---"," ").replace("—",", ")
    texto = re.sub(r'\*+', '', texto)
    texto = re.sub(r'#+', '', texto)
    texto = re.sub(r'[_`~>]', '', texto)
    texto = texto.replace('✅','Correcto.').replace('❌','Incorrecto.')
    texto = texto.replace('Ejemplo:', 'Mira este ejemplo... ')
    texto = texto.replace("\\","").replace("{"," ").replace("}"," ").replace("["," ").replace("]"," ")
    texto = texto.replace("sqrt"," raiz cuadrada de ").replace("^2"," al cuadrado ").replace("^3"," al cubo ").replace("/"," dividido entre ")
    return texto.strip()

async def _voz_un_pedazo(texto):
    c = edge_tts.Communicate(limpiar(texto), VOZ_UNICA, rate=VELOCIDAD)
    mp3 = b""
    async for chunk in c.stream():
        if chunk["type"] == "audio": mp3 += chunk["data"]
    return mp3

def crear_mp3_completo(texto):
    # Parte el texto largo en pedazos de 900 caracteres por punto, los une en UN solo audio
    # Asi la voz habla de inicio a fin, sin cortarse
    try:
        texto = limpiar(texto)
        if not texto: return None
        # Partir por oraciones
        pedazos = []
        actual = ""
        for oracion in re.split(r'(?<=[.!?])\s+', texto):
            if len(actual) + len(oracion) > 900:
                pedazos.append(actual); actual = oracion
            else:
                actual += " " + oracion
        if actual.strip(): pedazos.append(actual)

        mp3_total = b""
        for pedazo in pedazos:
            loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
            mp3 = loop.run_until_complete(_voz_un_pedazo(pedazo)); loop.close()
            mp3_total += mp3
        return mp3_total if mp3_total else None
    except Exception as e:
        st.error(f"Error de audio: {e}")
        return None

def hablar_auto(texto, key):
    # Solo habla 1 vez por paso, no en cada recarga, no hace scroll
    if st.session_state.get("ultimo_audio_key") == key: return
    st.session_state["ultimo_audio_key"] = key
    mp3 = crear_mp3_completo(texto)
    if mp3:
        b64 = base64.b64encode(mp3).decode()
        # Reproductor DENTRO de la app, no te saca
        st.markdown(f'<audio autoplay controls style="width:100%" src="data:audio/mp3;base64,{b64}">', unsafe_allow_html=True)

# ===== GROQ =====
def generar_contenido(API_KEY, curso, nivel, tema, cant):
    try:
        url = "https://api.groq.com/openai/v1/chat/completions"
        head = {"Authorization": "Bearer "+API_KEY, "Content-Type":"application/json"}
        prompt = f"""Eres tutor experto en {curso} nivel {nivel}.
Crea una clase de {tema} con esta estructura EXACTA:
PASO 1:
TITULO: ...
EXPLICACION: Explica completo de inicio a fin, con ejemplo
IMAGEN: Describe que debe ver el alumno
PREGUNTA: ...
A) ...
B) ...
C) ...
D) ...
CORRECTA: A/B/C/D
PORQUE: Explicacion corta de por que es correcta
Haz 4 pasos asi. Explica como profesor humano, paso a paso, sin saltarte nada."""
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
        msg = f"Eres tutor humano, corto y claro. Clase: {contenido}. Alumno dice: {texto}. Si acerto felicitalo, si fallo explicale por que con cariño y con ejemplo."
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
# ===== PASOS + IMAGEN + VIDEO DENTRO =====
def parsear_pasos(contenido):
    partes = re.split(r'PASO\s*\d+', contenido, flags=re.I)
    partes = [p.strip() for p in partes if p.strip()]
    pasos=[]
    for i,p in enumerate(partes[:4]):
        m_preg = re.search(r'PREGUNTA:\s*(.+)', p, re.I)
        m_a = re.search(r'A\)\s*(.+)', p); m_b=re.search(r'B\)\s*(.+)', p)
        m_c = re.search(r'C\)\s*(.+)', p); m_d=re.search(r'D\)\s*(.+)', p)
        m_corr = re.search(r'CORRECTA:\s*([A-D])', p, re.I)
        m_porque = re.search(r'PORQUE:\s*(.+)', p, re.I|re.S)
        m_img = re.search(r'IMAGEN:\s*(.+)', p, re.I)
        if m_preg and m_a:
            pasos.append({
                "titulo": f"Paso {i+1}",
                "explicacion": p[:1500],
                "imagen_desc": m_img.group(1).strip()[:200] if m_img else "Mira la imagen de este paso",
                "pregunta": m_preg.group(1).strip(),
                "opciones": [m_a.group(1).strip(), m_b.group(1).strip() if m_b else "", m_c.group(1).strip() if m_c else "", m_d.group(1).strip() if m_d else ""],
                "correcta": m_corr.group(1).upper() if m_corr else "A",
                "porque": m_porque.group(1).strip()[:600] if m_porque else "Muy bien, esa es la correcta."
            })
        else:
            pasos.append({
                "titulo": f"Paso {i+1}",
                "explicacion": p[:1500],
                "imagen_desc": "Mira la imagen, esta es la parte clave",
                "pregunta": "¿Entendiste este paso?",
                "opciones": ["Si, lo entendi", "Mas o menos", "No, repitemelo", "Quiero otro ejemplo"],
                "correcta": "A",
                "porque": "Perfecto, si lo entendiste seguimos."
            })
    if not pasos:
        pasos=[{"titulo":"Paso 1","explicacion":contenido[:1500],"imagen_desc":"Mira la imagen","pregunta":"¿Entendiste?","opciones":["Si","Mas o menos","No","Otro ejemplo"],"correcta":"A","porque":"Vamos bien."}]
    return pasos

def dibujar_figura(tema, texto_paso, ruta):
    try:
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6,4))
        ax.set_facecolor("#1a1a1a"); fig.patch.set_facecolor("#1a1a1a")
        ax.set_xlim(0,10); ax.set_ylim(0,6); ax.axis("off")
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

def video_dentro_tutor(busqueda, numero=0):
    tema_low = busqueda.lower()
    if "pitag" in tema_low or "triang" in tema_low:
        vids = ["0y8p8Zv0s1g", "IvYKP8qFhI8", "CAkMUdeB06o"]
    elif "fraccion" in tema_low:
        vids = ["eK2s8fB3l6c", "9v9v8h3y3kQ"]
    else:
        vids = ["IvYKP8qFhI8", "0y8p8Zv0s1g"]
    vid = vids[numero % len(vids)]
    html = f"""
    <div style="background:#000; border-radius:12px; overflow:hidden;">
    <iframe width="100%" height="315" src="https://www.youtube-nocookie.com/embed/{vid}?rel=0" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen style="border:none;"></iframe>
    </div>
    <p style="color:#aaa; font-size:12px;">🎬 Video dentro de Tutor IA - No te saca de la app</p>
    """
    components.html(html, height=350)

def crear_pdf(nombre, curso, programa, nivel, tema, tarea, cant):
    pdf = FPDF(); pdf.set_auto_page_break(auto=True, margin=15); pdf.add_page()
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 12, "TUTOR IA - TAREA", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, f"Estudiante: {nombre}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Curso: {curso} - {programa}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Tema: {tema} - Cantidad: {cant}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4); pdf.set_font("Helvetica", "B", 13); pdf.cell(0, 10, "TU TAREA", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    limpio = tarea.encode("latin-1", "ignore").decode("latin-1")
    pdf.multi_cell(0, 7, limpio)
    return bytes(pdf.output())
# ===== INICIO =====
st.title("🎮 TUTOR IA - APRENDE JUGANDO")
nombre = st.text_input("Como te llamas?", value=datos_guardados.get("nombre",""), placeholder="Escribe tu nombre")
if not nombre: nombre="amigo"
else: st.success("Hola "+nombre)

c1,c2,c3,c4=st.columns(4)
c1.metric("Puntos", st.session_state.puntos)
c2.metric("Racha", st.session_state.racha)
c3.metric("Tareas", st.session_state.tareas_hechas)
c4.metric("Paso", f"{st.session_state.paso+1} / {len(st.session_state.pasos) if st.session_state.pasos else 0}")

try: API_KEY=st.secrets["GROQ_API_KEY"]
except: API_KEY=""
if not API_KEY: API_KEY=st.sidebar.text_input("Ingresa tu API KEY de Groq", type="password")

curso=st.selectbox("Elige tu curso", ["Matemáticas","Comunicación","Arte y Cultura","Inglés","Competencias Digitales para la Industria","Introducción a las Tecnologías","Física y Química","Programación"])
programa=st.selectbox("Elige tu programa", ["SENATI","SENA","CETPRO","Otro"])
nivel=st.selectbox("Elige tu nivel", ["Basico","Intermedio","Avanzado"])
tema=st.text_input("Que tema quieres aprender hoy?", "Teorema de Pitagoras")
cant=st.slider("Cuantos ejercicios?", 3, 10, 5)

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
# ===== CLASE INTERACTIVA EN TIEMPO REAL - PROFESOR HUMANO =====
if st.session_state.clase_activa and st.session_state.pasos:
    pasos=st.session_state.pasos
    idx=st.session_state.paso
    paso=pasos[idx]

    st.markdown("---")
    st.subheader(f"{paso['titulo']} - {tema}")

    # 1. IMAGEN QUE COINCIDE CON LA VOZ
    ruta_img=tempfile.NamedTemporaryFile(delete=False, suffix=".png").name
    dibujar_figura(tema, paso['explicacion'], ruta_img)
    st.image(ruta_img, caption=f"📷 {paso['imagen_desc']}", use_container_width=True)

    # 2. TEXTO COMPLETO - LA VOZ LO LEE TODO DE INICIO A FIN
    st.markdown(f"<div class='paso-actual'>{paso['explicacion']}</div>", unsafe_allow_html=True)

    # 3. VOZ COMPLETA, SE PARA EN "TE ESPERO" Y TE MUESTRA A,B,C,D
    texto_voz = f"{paso['explicacion']}. Ahora te pregunto. {paso['pregunta']}. Mira las alternativas. Te espero, piensa bien, cuando tengas tu respuesta, marcala."
    if not st.session_state.esperando_respuesta and not st.session_state.feedback:
        hablar_auto(texto_voz, key=f"paso_{idx}")
        st.session_state.esperando_respuesta=True
        st.rerun()

    # 4. INTERFAZ MARCAR ALTERNATIVA - AQUI TE ESPERA, NO AVANZA SOLA
    if st.session_state.esperando_respuesta and not st.session_state.feedback:
        st.markdown("### ✋ Te espero... Marca tu respuesta")
        st.write(f"**{paso['pregunta']}**")
        letras=["A","B","C","D"]
        opcion = st.radio("Elige la correcta:", [f"{letras[i]} - {paso['opciones'][i]}" for i in range(4)], key=f"resp_{idx}", index=None)
        if st.button("✅ Confirmar mi respuesta", use_container_width=True):
            if opcion is None:
                st.warning("Marca una alternativa primero")
            else:
                elegida=opcion[0]; correcta=paso['correcta']
                if elegida==correcta:
                    st.session_state.feedback=f"✅ ¡MUY BIEN {nombre}! Correcto. {paso['porque']} Ya dominas este paso."
                    st.session_state.puntos+=10; st.session_state.racha+=1
                else:
                    st.session_state.feedback=f"❌ Casi, casi {nombre}. Tu marcaste {elegida}, pero la correcta es {correcta}. {paso['porque']} Mira de nuevo la imagen, asi se aprende."
                    st.session_state.racha=0
                st.session_state.ultimo_audio_key=""
                st.rerun()

    # 5. EL TUTOR REACCIONA CON VOZ Y SIGUE - TIEMPO REAL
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
            st.success("🎉 Terminaste la clase. Eres un capo.")
            if st.button("🔁 Repetir clase"):
                st.session_state.paso=0; st.session_state.esperando_respuesta=False; st.session_state.feedback=""; st.session_state.ultimo_audio_key=""; st.rerun()

    # 6. HABLAR CON TU TUTOR POR VOZ
    st.markdown("---")
    st.subheader("🎤 Habla con tu tutor - Di: Hola Tutor")
    audio=st.audio_input("Graba tu voz")
    texto=""
    if audio is not None:
        with open("voz.wav","wb") as f: f.write(audio.getbuffer())
        texto=voz_a_texto(API_KEY,"voz.wav")
        st.write("Dijiste: "+texto)
    texto_escrito=st.text_input("O escribelo aqui", key="chat_texto")
    if texto_escrito: texto=texto_escrito
    if texto:
        if "hola tutor" in texto.lower():
            resp=f"Hola {nombre}, que gusto escucharte. Dime que tema quieres aprender hoy?"
            st.write("Tutor: "+resp); hablar_auto(resp, key=f"hola_{texto[:10]}")
        else:
            resp=responder_tutor(API_KEY, texto, st.session_state.get("contenido",""))
            st.write("Tutor: "+resp); hablar_auto(resp, key=f"chat_{texto[:20]}")

           # 7. VIDEOS RECOMENDADOS
        st.markdown("---")
        video_dentro_tutor(f"{curso} {tema} pitagoras", numero=0)
        st.markdown("**2. Ejercicios resueltos - Se reproduce aqui mismo**")
        video_dentro_tutor(f"{curso} {tema} pitagoras", numero=1)
               # 8. TAREA
        st.markdown("---")
        st.subheader("📝 Tarea para resolver")
        archivo = st.file_uploader("Sube tu tarea en foto o PDF", type=["png","jpg","jpeg","pdf"], key="archivo_tarea")
        if archivo is not None:
            if archivo.type=="application/pdf":
                st.success(f"PDF subido: {archivo.name}")
            else: st.image(archivo, caption=archivo.name, width=300)
        if st.button("Entregar tarea ✅"):
            st.success("¡Tarea entregada! Tu tutor la va a revisar.")
            st.balloons()
            st.session_state.tareas_hechas+=1
            pdf_bytes = crear_pdf(nombre, curso, programa, nivel, temas, st.session_state.get("contenido",""), cant)
            st.download_button("⬇️ Descargar mi tarea en PDF", pdf_bytes, file_name=f"tarea_{tema}.pdf", mime="application/pdf")