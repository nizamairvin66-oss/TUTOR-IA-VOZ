import streamlit as st
import requests
import json

st.set_page_config(page_title="TUTOR IA", page_icon="🎓", layout="wide")

# Tu clave de Groq - revisa que esté en Secrets también
try:
    API_KEY = st.secrets["GROQ_API_KEY"]
except:
    API_KEY = "TU_CLAVE_AQUI"

# --- DISEÑO LLAMATIVO 2DO VIDEO - FONDO NEGRO / AMARILLO ---
st.markdown("""
<style>
.stApp{background:#0B0F1A;color:white}
.stButton>button{background:linear-gradient(90deg,#FFC107,#FF9800) !important;color:black !important;font-weight:900 !important;border-radius:20px !important;height:52px !important;font-size:17px !important;box-shadow:0 4px 15px rgba(255,193,7,0.4)}
input, textarea, select{background:#1A2233 !important;color:white !important;border:1px solid #2A3550 !important;border-radius:15px !important}
.chat-tu{background:#FFC107;color:black;padding:12px 14px;border-radius:18px 18px 4px 18px;margin:8px 0;margin-left:30px;font-weight:600}
.chat-tutor{background:#FFC107;color:black;padding:14px;border-radius:18px;margin:8px 0;font-weight:600}
.card{background:#161E2E;padding:16px;border-radius:20px;margin:12px 0;border:1px solid #2A3550}
.card-amarilla{background:#FFC107;color:black;padding:16px;border-radius:20px;margin:12px 0;font-weight:700}
.titulo-grande{font-size:32px;font-weight:900}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="titulo-grande">🎓 TUTOR IA</div>', unsafe_allow_html=True)
st.markdown('<div style="font-size:22px;font-weight:800;">APRENDE JUGANDO</div>', unsafe_allow_html=True)
st.write("Habla con tu Tutor en vivo, como un profesor de verdad")
# --- GROQ CORREGIDO - NO SE CORTA ---
def llamar_groq(prompt, max_tokens=1800):
    for modelo in ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]:
        try:
            url = "https://api.groq.com/openai/v1/chat/completions"
            headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
            data = {"model": modelo, "messages": [{"role":"system","content":"Responde SOLO JSON válido, corto, sin texto fuera."},{"role":"user","content": prompt}], "temperature": 0.5, "max_tokens": max_tokens}
            r = requests.post(url, headers=headers, json=data, timeout=30)
            contenido = r.json()["choices"][0]["message"]["content"]
            contenido = contenido.strip().replace("```json","").replace("```","").strip()
            inicio = contenido.find("{"); fin = contenido.rfind("}")+1
            if inicio>=0 and fin>inicio:
                return json.loads(contenido[inicio:fin])
        except:
            continue
    return None

def clase_respaldo_pitagoras():
    return {
        "teoria": "El Teorema de Pitágoras solo se cumple en triángulos rectángulos, que tienen un ángulo de 90 grados. Dice que la suma de los cuadrados de los dos catetos es igual al cuadrado de la hipotenusa. La fórmula es a² + b² = c², donde a y b son los catetos y c es la hipotenusa, el lado más largo y está frente al ángulo recto. Fue descubierto por Pitágoras alrededor del siglo VI a.C. Sirve para calcular un lado desconocido cuando ya conoces los otros dos.",
        "pasos": ["Paso 1: Identifica la hipotenusa, es el lado más largo, frente al ángulo de 90°.", "Paso 2: Identifica los dos catetos, los lados que forman el ángulo recto.", "Paso 3: Aplica la fórmula a² + b² = c².", "Paso 4: Si buscas hipotenusa, suma y saca raíz. Si buscas un cateto, resta y saca raíz."],
        "ejemplos": [
            "Ejemplo 1: Catetos 3 y 4. Solución: 3² + 4² = 9 + 16 = 25. Hipotenusa = raíz de 25 = 5.",
            "Ejemplo 2: Catetos 6 y 8. Solución: 6² + 8² = 36 + 64 = 100. Hipotenusa = raíz de 100 = 10.",
            "Ejemplo 3: En Tumbes, una escalera de 5 metros está apoyada en una pared, la base está a 3 metros de la pared. ¿Qué altura alcanza? Solución: 3² + altura² = 5², 9 + altura² = 25, altura² = 16, altura = 4 metros."
        ],
        "ejercicios": [
            {"pregunta": "Un triángulo rectángulo tiene catetos 3 y 4. ¿Cuánto mide la hipotenusa?", "opciones": ["A) 5", "B) 6", "C) 7", "D) 12"], "correcta": "A", "solucion": "3²+4²=9+16=25, raíz de 25=5"},
            {"pregunta": "Catetos 6 y 8. ¿Hipotenusa?", "opciones": ["A) 9", "B) 10", "C) 12", "D) 14"], "correcta": "B", "solucion": "36+64=100, raíz=10"},
            {"pregunta": "Hipotenusa 13 y cateto 5. ¿Otro cateto?", "opciones": ["A) 10", "B) 11", "C) 12", "D) 8"], "correcta": "C", "solucion": "169-25=144, raíz=12"},
            {"pregunta": "¿Cuál es la fórmula del Teorema de Pitágoras?", "opciones": ["A) a² + b² = c²", "B) a + b = c", "C) a² - b² = c²", "D) a x b = c"], "correcta": "A", "solucion": "La fórmula es a² + b² = c²"},
            {"pregunta": "Catetos 5 y 12. ¿Hipotenusa?", "opciones": ["A) 10", "B) 13", "C) 15", "D) 17"], "correcta": "B", "solucion": "25+144=169, raíz=13"},
        ],
        "resumen": "Pitágoras solo sirve para triángulos rectángulos. La fórmula es a² + b² = c². La hipotenusa es siempre el lado más largo."
    }

def generar_clase_extensa(curso, tema, nivel):
    prompt = f"""Eres profesor de {curso}, tema {tema}, nivel {nivel}.
    Devuelve SOLO JSON, CORTO:
    {{"teoria": "Explicación clara en 6 frases", "pasos": ["Paso 1", "Paso 2", "Paso 3"], "ejemplos": ["Ejemplo 1 con números y solución", "Ejemplo 2 con números y solución"], "ejercicios": [{{"pregunta": "Pregunta real", "opciones": ["A) ...","B) ...","C) ...","D) ..."], "correcta": "A", "solucion": "Solución paso a paso"}}], "resumen": "Resumen en 2 frases"}}
    Haz 5 ejercicios reales.
    """
    datos = llamar_groq(prompt, max_tokens=1800)
    if datos and "teoria" in datos:
        return datos
    return clase_respaldo_pitagoras()
# --- PANTALLA PRINCIPAL ---
if "clase" not in st.session_state:
    st.session_state.clase = None
if "indice_ej" not in st.session_state:
    st.session_state.indice_ej = 0
if "feedback" not in st.session_state:
    st.session_state.feedback = ""

curso = st.selectbox("Curso", ["Matemática", "Comunicación", "Ciencia", "Historia"])
tema = st.text_input("¿Qué tema quieres aprender?", value="Teorema de Pitágoras")
nivel = st.selectbox("Nivel", ["Primaria", "Secundaria", "Preuniversitario"])

if st.button("🚀 INICIAR CLASE"):
    with st.spinner("Preparando tu clase..."):
        clase = generar_clase_extensa(curso, tema, nivel)
        st.session_state.clase = clase
        st.session_state.indice_ej = 0
        st.session_state.feedback = ""
    st.rerun()

# --- MOSTRAR CLASE ---
if st.session_state.clase:
    clase = st.session_state.clase
    st.markdown(f'<div class="card-amarilla">📚 {curso} - {tema}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="card"><b>📖 TEORÍA</b><br>{clase.get("teoria","")}</div>', unsafe_allow_html=True)
    st.markdown("### 📝 PASOS")
    for p in clase.get("pasos", []):
        st.write(p)
    st.markdown("### 💡 EJEMPLOS")
    for e in clase.get("ejemplos", []):
        st.markdown(f'<div class="card">{e}</div>', unsafe_allow_html=True)
    st.markdown("### 🎯 PRACTICA")
    ejercicios = clase.get("ejercicios", [])
    if ejercicios:
        idx = st.session_state.indice_ej
        if idx < len(ejercicios):
            ej = ejercicios[idx]
            st.markdown(f'<div class="card-amarilla">Pregunta {idx+1} de {len(ejercicios)}<br>{ej["pregunta"]}</div>', unsafe_allow_html=True)
            respuesta = st.radio("Elige tu respuesta:", ej["opciones"], key=f"resp_{idx}")
            if st.button("✅ RESPONDER"):
                letra = respuesta[0]
                if letra == ej["correcta"]:
                    st.session_state.feedback = f"✅ ¡Correcto! {ej.get('solucion','')}"
                else:
                    st.session_state.feedback = f"❌ Casi. La correcta es {ej['correcta']}. {ej.get('solucion','')}"
            if st.session_state.feedback:
                st.write(st.session_state.feedback)
                if st.button("➡️ SIGUIENTE PREGUNTA"):
                    st.session_state.indice_ej += 1
                    st.session_state.feedback = ""
                    st.rerun()
        else:
            st.markdown(f'<div class="card-amarilla">🎉 ¡Terminaste! {clase.get("resumen","")}</div>', unsafe_allow_html=True)
            if st.button("🔄 OTRA CLASE"):
                st.session_state.clase = None
                st.rerun()