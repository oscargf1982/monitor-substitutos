"""
check_lista.py
Consulta la lista de substitutos de Francés Primaria (597033)
de edu.xunta.gal, detecta cambios y envía email si los hay.
"""

import requests
from bs4 import BeautifulSoup
import json
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

BASE_URL = "https://www.edu.xunta.gal/substitutoslistas"
CORPO = "597"
ESPECIALIDADE = "33"
SITUACION = "0"
AMBITO = "-1"
DATA_FILE = "docs/data/lista_actual.json"
HISTORIAL_FILE = "docs/data/historial.json"


def get_token_and_session():
    """Obtiene un token CSRF fresco y una sesión válida."""
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    })
    # Primera petición para obtener sesión y token
    r = session.get(f"{BASE_URL}/ListadoSubstitutos.do", timeout=15)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    # Buscar el token en los enlaces de la página
    token = None
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if "OWASP_CSRFTOKEN=" in href:
            token = href.split("OWASP_CSRFTOKEN=")[1].split("&")[0]
            break

    if not token:
        raise Exception("No se pudo obtener el token CSRF")

    return session, token


def get_pagina(session, token, page):
    """Obtiene una página de la lista."""
    params = {
        "OWASP_CSRFTOKEN": token,
        "corpo": CORPO,
        "especialidade": ESPECIALIDADE,
        "lingua": "",
        "searchid": "",
        "DIALOG-EVENT-listadoSubstitutos": "Buscar",
        "situacion": SITUACION,
        "ambito": AMBITO,
        "page": str(page)
    }
    r = session.get(f"{BASE_URL}/ListadoSubstitutos.do", params=params, timeout=15)
    r.raise_for_status()
    return r.text


def parsear_lista(html):
    """Extrae la lista de substitutos del HTML."""
    soup = BeautifulSoup(html, "html.parser")
    personas = []

    tabla = soup.find("table")
    if not tabla:
        return personas

    filas = tabla.find_all("tr")[1:]  # saltar cabecera
    for fila in filas:
        celdas = fila.find_all("td")
        if len(celdas) >= 6:
            personas.append({
                "posicion": celdas[0].get_text(strip=True),
                "nombre": celdas[1].get_text(strip=True),
                "colectivo": celdas[2].get_text(strip=True),
                "especialidade": celdas[3].get_text(strip=True),
                "linguas": celdas[4].get_text(strip=True),
                "ocupado": celdas[5].get_text(strip=True),
                "renuncia": celdas[7].get_text(strip=True) if len(celdas) > 7 else ""
            })
    return personas


def obtener_lista_completa():
    """Obtiene todas las páginas de la lista."""
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M')}] Consultando edu.xunta.gal...")
    session, token = get_token_and_session()

    todas = []
    for page in [1, 2]:
        html = get_pagina(session, token, page)
        personas = parsear_lista(html)
        if not personas:
            break
        todas.extend(personas)
        print(f"  Página {page}: {len(personas)} personas")

    print(f"  Total: {len(todas)} personas")
    return todas


def cargar_json(path):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def guardar_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def detectar_cambios(anterior, actual):
    """Compara dos listas y devuelve los cambios."""
    cambios = {"nuevos": [], "eliminados": [], "modificados": []}

    nombres_ant = {p["nombre"]: p for p in anterior}
    nombres_act = {p["nombre"]: p for p in actual}

    # Nuevos (aparecen en actual pero no en anterior)
    for nombre, persona in nombres_act.items():
        if nombre not in nombres_ant:
            cambios["nuevos"].append(persona)

    # Eliminados (estaban en anterior pero no en actual)
    for nombre, persona in nombres_ant.items():
        if nombre not in nombres_act:
            cambios["eliminados"].append(persona)

    # Modificados (cambia posición, ocupado, renuncia...)
    for nombre in nombres_act:
        if nombre in nombres_ant:
            p_ant = nombres_ant[nombre]
            p_act = nombres_act[nombre]
            diffs = []
            for campo in ["posicion", "ocupado", "renuncia", "linguas"]:
                if p_ant.get(campo) != p_act.get(campo):
                    diffs.append(f"{campo}: '{p_ant.get(campo)}' → '{p_act.get(campo)}'")
            if diffs:
                cambios["modificados"].append({
                    "nombre": nombre,
                    "cambios": diffs,
                    "antes": p_ant,
                    "despues": p_act
                })

    return cambios


def enviar_email(cambios, fecha):
    """Envía email con el resumen de cambios."""
    email_origen = os.environ.get("GMAIL_USER")
    email_password = os.environ.get("GMAIL_PASSWORD")
    email_destino = os.environ.get("EMAIL_DESTINO", email_origen)

    if not email_origen or not email_password:
        print("⚠️  Variables de email no configuradas, saltando envío.")
        return

    total = len(cambios["nuevos"]) + len(cambios["eliminados"]) + len(cambios["modificados"])
    asunto = f"[Xunta] {total} cambios en lista Francés Primaria – {fecha}"

    # Construir cuerpo HTML
    html = f"""
    <html><body style="font-family: Arial, sans-serif; max-width: 700px; margin: auto;">
    <h2 style="color: #003399;">📋 Cambios en Lista de Substitutos</h2>
    <p>Especialidade: <strong>597033 – Lingua estranxeira: Francés (Mestres)</strong></p>
    <p>Fecha de consulta: <strong>{fecha}</strong></p>
    <hr>
    """

    if cambios["nuevos"]:
        html += f"<h3 style='color: green;'>✅ Nuevas incorporaciones ({len(cambios['nuevos'])})</h3><ul>"
        for p in cambios["nuevos"]:
            html += f"<li><strong>#{p['posicion']}</strong> – {p['nombre']} (Ocupado: {p['ocupado']})</li>"
        html += "</ul>"

    if cambios["eliminados"]:
        html += f"<h3 style='color: red;'>❌ Eliminados de la lista ({len(cambios['eliminados'])})</h3><ul>"
        for p in cambios["eliminados"]:
            html += f"<li><strong>#{p['posicion']}</strong> – {p['nombre']}</li>"
        html += "</ul>"

    if cambios["modificados"]:
        html += f"<h3 style='color: orange;'>🔄 Modificados ({len(cambios['modificados'])})</h3><ul>"
        for m in cambios["modificados"]:
            html += f"<li><strong>{m['nombre']}</strong>: {'; '.join(m['cambios'])}</li>"
        html += "</ul>"

    html += """
    <hr>
    <p style="color: gray; font-size: 12px;">
        Monitorización automática de edu.xunta.gal/substitutoslistas<br>
        Consulta el historial completo en tu GitHub Pages.
    </p>
    </body></html>
    """

    msg = MIMEMultipart("alternative")
    msg["Subject"] = asunto
    msg["From"] = email_origen
    msg["To"] = email_destino
    msg.attach(MIMEText(html, "html"))

    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(email_origen, email_password)
            server.sendmail(email_origen, email_destino, msg.as_string())
        print(f"✅ Email enviado a {email_destino}")
    except Exception as e:
        print(f"❌ Error enviando email: {e}")


def actualizar_historial(cambios, fecha, total_actual):
    """Añade una entrada al historial."""
    historial = cargar_json(HISTORIAL_FILE) or []
    historial.append({
        "fecha": fecha,
        "total": total_actual,
        "nuevos": len(cambios["nuevos"]),
        "eliminados": len(cambios["eliminados"]),
        "modificados": len(cambios["modificados"]),
        "detalle": cambios
    })
    # Guardar solo los últimos 60 registros
    guardar_json(HISTORIAL_FILE, historial[-60:])


def main():
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M")

    # 1. Obtener lista actual
    lista_actual = obtener_lista_completa()
    if not lista_actual:
        print("❌ No se pudo obtener la lista")
        return

    # 2. Cargar lista anterior
    datos_anteriores = cargar_json(DATA_FILE)
    lista_anterior = datos_anteriores.get("personas", []) if datos_anteriores else None

    # 3. Guardar lista actual
    guardar_json(DATA_FILE, {
        "fecha_ultima_consulta": fecha,
        "total": len(lista_actual),
        "personas": lista_actual
    })

    # 4. Comparar y actuar
    if lista_anterior is None:
        print("📝 Primera ejecución: lista guardada como referencia inicial.")
        actualizar_historial({"nuevos": lista_actual, "eliminados": [], "modificados": []}, fecha, len(lista_actual))
        return

    cambios = detectar_cambios(lista_anterior, lista_actual)
    total_cambios = len(cambios["nuevos"]) + len(cambios["eliminados"]) + len(cambios["modificados"])

    print(f"  Nuevos: {len(cambios['nuevos'])} | Eliminados: {len(cambios['eliminados'])} | Modificados: {len(cambios['modificados'])}")

    actualizar_historial(cambios, fecha, len(lista_actual))

    if total_cambios > 0:
        print(f"🔔 {total_cambios} cambios detectados. Enviando email...")
        enviar_email(cambios, fecha)
    else:
        print("✅ Sin cambios en la lista.")


if __name__ == "__main__":
    main()
