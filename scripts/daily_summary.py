#!/usr/bin/env python3
"""
big-pickle-portfolio: Resumen diario del portfolio
Genera estadísticas y las publica como issue o las envía a Telegram
"""
import os
import json
from datetime import datetime, timedelta
from urllib.request import Request, urlopen

# ─── Configuración ───────────────────────────────────────────────────────────

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
NVIDIA_API_KEY = os.environ.get("NVIDIA_API_KEY", "")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

# ─── GitHub API ──────────────────────────────────────────────────────────────

def get_user_repos(username: str) -> list:
    """Obtiene repositorios del usuario."""
    url = f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated"
    req = Request(url)
    req.add_header("Authorization", f"token {GITHUB_TOKEN}")
    req.add_header("Accept", "application/vnd.github.v3+json")
    
    try:
        with urlopen(req) as resp:
            return json.loads(resp.read())
    except Exception as e:
        print(f"[ERROR] Repos: {e}")
        return []

def get_recent_issues(username: str, days: int = 1) -> list:
    """Obtiene issues recientes de todos los repos."""
    since = (datetime.utcnow() - timedelta(days=days)).isoformat()
    url = f"https://api.github.com/search/issues?q=author:{username}+created:>{since}&sort=created"
    req = Request(url)
    req.add_header("Authorization", f"token {GITHUB_TOKEN}")
    req.add_header("Accept", "application/vnd.github.v3+json")
    
    try:
        with urlopen(req) as resp:
            data = json.loads(resp.read())
            return data.get("items", [])
    except Exception as e:
        print(f"[ERROR] Issues: {e}")
        return []

def get_recent_activity(username: str, days: int = 1) -> dict:
    """Obtiene actividad reciente del usuario."""
    url = f"https://api.github.com/users/{username}/events?per_page=30"
    req = Request(url)
    req.add_header("Authorization", f"token {GITHUB_TOKEN}")
    
    try:
        with urlopen(req) as resp:
            events = json.loads(resp.read())
            cutoff = datetime.utcnow() - timedelta(days=days)
            
            activity = {
                "commits": 0,
                "issues_opened": 0,
                "issues_commented": 0,
                "prs_created": 0,
                "repos_updated": set(),
            }
            
            for event in events:
                created = datetime.fromisoformat(event["created_at"].replace("Z", "+00:00"))
                if created.replace(tzinfo=None) < cutoff:
                    continue
                
                if event["type"] == "PushEvent":
                    activity["commits"] += len(event["payload"].get("commits", []))
                    activity["repos_updated"].add(event["repo"]["name"])
                elif event["type"] == "IssuesEvent":
                    activity["issues_opened"] += 1
                elif event["type"] == "IssueCommentEvent":
                    activity["issues_commented"] += 1
                elif event["type"] == "PullRequestEvent":
                    activity["prs_created"] += 1
            
            activity["repos_updated"] = list(activity["repos_updated"])
            return activity
    except Exception as e:
        print(f"[ERROR] Activity: {e}")
        return {}

# ─── Generación de resumen ──────────────────────────────────────────────────

def generate_summary(repos: list, activity: dict) -> str:
    """Genera un resumen legible de la actividad."""
    summary = f"""📊 **Resumen del Portfolio** — {datetime.now().strftime('%d/%m/%Y')}

**Actividad de hoy:**
- Commits: {activity.get('commits', 0)}
- Issues abiertos: {activity.get('issues_opened', 0)}
- Comentarios: {activity.get('issues_commented', 0)}
- PRs creados: {activity.get('prs_created', 0)}

**Repositorios activos:** {len(activity.get('repos_updated', []))}

**Top repos por actividad:**
"""
    
    # Ordenar repos por última actualización
    repos_sorted = sorted(repos, key=lambda r: r.get("pushed_at", ""), reverse=True)[:5]
    for repo in repos_sorted:
        stars = repo.get("stargazers_count", 0)
        forks = repo.get("forks_count", 0)
        summary += f"- **{repo['name']}** ⭐{stars} 🍴{forks}\n"
    
    summary += f"\n**Total de repos públicos:** {len(repos)}"
    
    return summary

# ─── Notificación ────────────────────────────────────────────────────────────

def notify_telegram(message: str):
    """Envía resumen a Telegram."""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("[SKIP] Telegram no configurado")
        return
    
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = json.dumps({
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "Markdown",
    }).encode()
    
    req = Request(url, data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    
    try:
        with urlopen(req) as resp:
            print("[OK] Telegram notificado")
    except Exception as e:
        print(f"[ERROR] Telegram: {e}")

# ─── Main ────────────────────────────────────────────────────────────────────

def main():
    username = "oficinabarreal"
    
    print(f"Generando resumen para @{username}...")
    
    repos = get_user_repos(username)
    activity = get_recent_activity(username)
    
    summary = generate_summary(repos, activity)
    print(summary)
    
    # Notificar a Telegram si hay actividad
    if activity.get("commits", 0) > 0 or activity.get("issues_opened", 0) > 0:
        notify_telegram(summary)
    else:
        print("[SKIP] Sin actividad notable, no se notifica")

if __name__ == "__main__":
    main()
