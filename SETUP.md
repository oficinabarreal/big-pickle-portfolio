# Guía de Configuración

## Paso 1: Crear el repositorio

```bash
# Crear repo en GitHub
gh repo create big-pickle-portfolio --private --source=. --push

# O si ya existe, solo pushear
git remote add origin https://github.com/oficinabarreal/big-pickle-portfolio.git
git push -u origin main
```

## Paso 2: Configurar Secrets

### NVIDIA API Key (para generar respuestas)

1. Ir a https://build.nvidia.com/
2. Crear cuenta (gratis)
3. Generar API key
4. Agregar a GitHub:

```bash
gh secret set NVIDIA_API_KEY --body "nvapi-tu_key_aqui"
```

### GitHub Token (para responder a issues)

```bash
# Crear token con permisos de issues
gh auth login  # Si no estás logueado
gh secret set GITHUB_TOKEN --body "ghp_tu_token_aqui"
```

### Telegram Bot (para notificaciones)

1. Hablar con @BotFather en Telegram
2. Crear nuevo bot: `/newbot`
3. Copiar el token
4. Obtener tu chat_id: hablar con @userinfobot
5. Agregar secrets:

```bash
gh secret set TELEGRAM_BOT_TOKEN --body "123456:ABC-tu_token"
gh secret set TELEGRAM_CHAT_ID --body "tu_chat_id"
```

## Paso 3: Activar el workflow

El workflow se activa automáticamente al pushear. Para probar:

1. Abrir un issue en cualquier repo de oficinabarreal
2. Esperar ~2 minutos
3. Verificar que el bot responda

## Paso 4: Personalizar respuestas

Editar `prompts/persona.md` para cambiar:
- Tono de voz
- Información que comparte
- Qué classifica como oportunidad vs spam

## Paso 5: Monitorear

```bash
# Ver logs del workflow
gh run list --workflow=portfolio-agent.yml

# Ver último run
gh run view
```
