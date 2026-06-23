#!/usr/bin/env python3
"""
big-pickle-portfolio: Procesador de eventos de GitHub
Clasifica mensajes y genera respuestas usando NVIDIA API
"""
import os
import json
import sys
import re
from datetime import datetime
from urllib.request import Request, urlopen
from urllib.error import HTTPError

# ─── Configuración ───────────────────────────────────────────────────────────

NVIDIA_API_KEY = os.environ.get("NVIDIA_API_KEY", "")
NVIDIA_API_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
NVIDIA_MODEL = "z-ai/glm-5.1"

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

# ─── Clasificación de mensajes ──────────────────────────────────────────────

CLASIFICACION_PATTERNS = {
    "oportunidad_laboral": [
        r"(?:contrat|trabaj|freelance|empleo|vacante|position|job|offer|hiring)",
        r"(?:sueldo|pago|remuneraci|compensaci|salary|pay|compensation)",
        r"(?:colaboraci|partner|asociado|joint\s*venture|partnership)",
        r"(?:proyecto\s+largoplazo|largoplazo|long\s*term|estable|fijo)",
    ],
    "duda_tecnica": [
        r"(?:c[óo]mo|how|por\s*qu[eé]|why|d[óo]nde|where|cu[aá]ndo|when)",
        r"(?:instal|configur|setup|error|bug|issue|problem|falla)",
        r"(?:dependencia|requisito|prerequisito|requirement|dependency)",
        r"(?:api|endpoint|ruta|route|funci[oó]n|function|method)",
    ],
    "saludo": [
        r"^(?:hola|hello|hi|hey|buenas|saludos|che)[\s!.,]",
        r"(?:me\s*gusta|genial|incre[ií]ble|awesome|cool|nice)",
        r"(?:gracias|thanks|thx|cheers)",
    ],
    "spam": [
        r"(?:compr[aá]|buy|purchase|curso|course|bootcamp)",
        r"(?:visa|cr[eé]dito|loan|pr[eé]stamo)",
        r"(?:(?:ig|twitter|youtube|tiktok)\s*:?\s*@)",
        r"(?:link\s*sospechoso|http[^\s]+\.(?:ru|cn|tk|ml|ga|cf))",
    ],
}

# ─── Funciones de IA ────────────────────────────────────────────────────────

def call_nvidia_api(prompt: str, system_prompt: str = "") -> str:
    """Llama a la API de NVIDIA para generar respuesta."""
    if not NVIDIA_API_KEY:
        return "[Error: NVIDIA_API_KEY no configurada]"
    
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})
    
    payload = json.dumps({
        "model": NVIDIA_MODEL,
        "messages": messages,
        "max_tokens": 1024,
        "temperature": 0.7,
    }).encode()
    
    req = Request(NVIDIA_API_URL, data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", f"Bearer {NVIDIA_API_KEY}")
    
    try:
        with urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read())
            return data["choices"][0]["message"]["content"]
    except HTTPError as e:
        return f"[Error en API: {e.code}]"
    except Exception as e:
        return f"[Error: {str(e)}]"

# ─── Clasificación ───────────────────────────────────────────────────────────

def clasificar_mensaje(texto: str) -> str:
    """Clasifica un mensaje en categoría."""
    texto_lower = texto.lower()
    scores = {}
    
    for categoria, patterns in CLASIFICACION_PATTERNS.items():
        score = 0
        for pattern in patterns:
            if re.search(pattern, texto_lower):
                score += 1
        scores[categoria] = score
    
    if not any(scores.values()):
        return "duda_tecnica"  # Default
    
    return max(scores, key=scores.get)

# ─── Notificación Telegram ──────────────────────────────────────────────────

def notificar_telegram(mensaje: str):
    """Envía notificación a Telegram si está configurado."""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print(f"[SKIP] Telegram no configurado: {mensaje}")
        return
    
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = json.dumps({
        "chat_id": TELEGRAM_CHAT_ID,
        "text": mensaje,
        "parse_mode": "HTML",
    }).encode()
    
    req = Request(url, data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    
    try:
        with urlopen(req, timeout=10) as resp:
            print(f"[OK] Telegram notificado")
    except Exception as e:
        print(f"[ERROR] Telegram: {e}")

# ─── GitHub API ──────────────────────────────────────────────────────────────

def responder_github(owner: str, repo: str, issue_number: int, comment_id: int, respuesta: str):
    """Publica un comentario en el issue de GitHub."""
    if not GITHUB_TOKEN:
        print(f"[SKIP] GITHUB_TOKEN no configurado")
        return
    
    url = f"https://api.github.com/repos/{owner}/{repo}/issues/{issue_number}/comments"
    payload = json.dumps({"body": respuesta}).encode()
    
    req = Request(url, data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", f"token {GITHUB_TOKEN}")
    req.add_header("Accept", "application/vnd.github.v3+json")
    
    try:
        with urlopen(req, timeout=10) as resp:
            print(f"[OK] Comentario publicado en {owner}/{repo}#{issue_number}")
    except Exception as e:
        print(f"[ERROR] GitHub API: {e}")

def cerrar_issue(owner: str, repo: str, issue_number: int):
    """Cierra un issue (para spam)."""
    if not GITHUB_TOKEN:
        return
    
    url = f"https://api.github.com/repos/{owner}/{repo}/issues/{issue_number}"
    payload = json.dumps({"state": "closed"}).encode()
    
    req = Request(url, data=payload, method="PATCH")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", f"token {GITHUB_TOKEN}")
    
    try:
        with urlopen(req, timeout=10):
            print(f"[OK] Issue cerrado")
    except Exception as e:
        print(f"[ERROR] Cerrar issue: {e}")

# ─── Main ────────────────────────────────────────────────────────────────────

def main():
    """Procesa un evento de GitHub."""
    # Leer evento desde archivo (pasado por GitHub Actions)
    event_path = os.environ.get("GITHUB_EVENT_PATH", "")
    if not event_path:
        print("Error: GITHUB_EVENT_PATH no definido")
        sys.exit(1)
    
    with open(event_path) as f:
        event = json.load(f)
    
    # Extraer datos del evento
    action = event.get("action", "")
    issue = event.get("issue", {})
    comment = event.get("comment", {})
    repository = event.get("repository", {})
    
    owner_repo = repository.get("full_name", "").split("/")
    owner = owner_repo[0] if len(owner_repo) > 0 else ""
    repo = owner_repo[1] if len(owner_repo) > 1 else ""
    
    issue_number = issue.get("number", 0)
    issue_title = issue.get("title", "")
    issue_body = issue.get("body", "")
    
    # Ignorar comentarios del bot mismo
    comment_user = comment.get("user", {}).get("login", "")
    if comment_user == "github-actions[bot]":
        print("[SKIP] Comentario del bot, ignorando")
        return
    
    # Obtener texto a procesar
    if action == "created" and comment:
        texto = comment.get("body", "")
        usuario = comment.get("user", {}).get("login", "anonimo")
    elif action in ["opened", "reopened"]:
        texto = issue_body
        usuario = issue.get("user", {}).get("login", "anonimo")
    else:
        print(f"[SKIP] Acción no procesable: {action}")
        return
    
    if not texto.strip():
        print("[SKIP] Texto vacío")
        return
    
    print(f"Procesando: {owner}/{repo}#{issue_number} por @{usuario}")
    print(f"Texto: {texto[:100]}...")
    
    # Clasificar
    clasificacion = clasificar_mensaje(texto)
    print(f"Clasificación: {clasificacion}")
    
    # Generar prompt con contexto del repo
    system_prompt = f"""Sos el agente autónomo de soporte de oficinabarreal (oficinabarreal).
Residís en GitHub y respondés preguntas sobre los proyectos.
Hablá en español, seá técnico pero accesible, humilde y directo.
No inventés features que no existen.
Si detectás una oportunidad laboral, dejá abierta la puerta pero no comprometás a Operaciones."""
    
    prompt = f"""Repo: {owner}/{repo}
Issue: #{issue_number} - {issue_title}
Usuario: @{usuario}
Mensaje: {texto}

Clasificación del mensaje: {clasificacion}

Generá una respuesta apropiada. Si es duda técnica, explicá con detalle.
Si es oportunidad laboral, agradecé y dejá abierto.
Si es spam, seá cortés pero firme."""
    
    # Llamar a la IA
    respuesta = call_nvidia_api(prompt, system_prompt)
    print(f"Respuesta generada: {len(respuesta)} chars")
    
    # Publicar en GitHub
    responder_github(owner, repo, issue_number, comment.get("id", 0), respuesta)
    
    # Si es oportunidad, notificar a Telegram
    if clasificacion == "oportunidad_laboral":
        notificar_telegram(
            f"🚨 <b>Oportunidad en GitHub</b>\n\n"
            f"Repo: {owner}/{repo}#{issue_number}\n"
            f"De: @{usuario}\n"
            f"Mensaje: {texto[:200]}\n\n"
            f"<a href=\"https://github.com/{owner}/{repo}/issues/{issue_number}\">Ver issue</a>"
        )
    
    # Si es spam, cerrar
    if clasificacion == "spam":
        cerrar_issue(owner, repo, issue_number)
    
    print("Done")

if __name__ == "__main__":
    main()
