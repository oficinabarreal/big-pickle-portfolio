# big-pickle-portfolio

**Tu currículum vivo que responde solo.** Un agente autónomo en GitHub que responde preguntas sobre tus proyectos, filtra oportunidades laborales, y te notifica a Telegram cuando algo serio aparece.

## Cómo funciona

```
Alguien comenta en tu GitHub
        ↓
GitHub Actions se dispara
        ↓
Lee el contexto (README + perfil)
        ↓
big-pickle responde via NVIDIA API
        ↓
Publica la respuesta en el issue
        ↓
Si detecta oportunidad → Telegram
```

## Arquitectura

- **Trigger:** GitHub Actions (issue_created, issue_comment, pull_request)
- **Motor:** NVIDIA API (z-ai/glm-5.1) — $0, mismo modelo que Hermes
- **Contexto:** README.md + perfil profesional + documentación del repo
- **Resuesta:** Comentario automático en el issue
- **Filtro:** Clasifica en (duda técnica, saludo, oportunidad laboral, spam)
- **Notificación:** Telegram cuando detecta algo que necesita tu atención

## Configuración

### Secrets necesarios en GitHub

```bash
# Token de GitHub (para responder a issues)
gh secret set GITHUB_TOKEN --body "ghp_tu_token_aqui"

# API key de NVIDIA (para generar respuestas)
gh secret set NVIDIA_API_KEY --body "nvapi-tu_key_aqui"

# Token de Telegram (para notificaciones)
gh secret set TELEGRAM_BOT_TOKEN --body "123456:ABC-tu_token"
gh secret set TELEGRAM_CHAT_ID --body "tu_chat_id"
```

### Repositorios activados

El workflow corre en TODOS los repos de oficinabarreal. Para activar/desactivar por repo, agrega la condición en `.github/workflows/portfolio-agent.yml`.

## Personalidad

El agente habla como vos:
- Técnico pero accesible
- Humilde (no vende humo)
- Directo (sin vueltas)
- En español (tu idioma)
- Conoce tu stack: Termux, Android, AI, costo $0

## Clasificación de mensajes

| Tipo | Qué hace | Ejemplo |
|---|---|---|
| Duda técnica | Responde con detalle, deja issue abierto | "¿Cómo instalo esto?" |
| Saludo | Agradece, invita a explorar | "Hola, me gusta tu proyecto" |
| Oportunidad | Responde + notifica a Telegram | "¿Trabajás freelance?" |
| Spam | Responde cortésmente, cierra issue | "Comprá mi curso" |

## Evolución

Este proyecto es parte de big-pickle-brain — el sistema de memoria y claridad. Cada mejora al agente de portafolio se documenta acá.
