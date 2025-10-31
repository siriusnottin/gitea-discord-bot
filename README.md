# Bot Discord pour les webhooks Gitea

Ce bot Discord reçoit les événements de Gitea via webhooks et les affiche de manière formatée dans un canal Discord, avec un contrôle complet sur les types d'événements à publier.

## Fonctionnalités

✅ Réception de webhooks Gitea via serveur HTTP intégré  
✅ Formatage élégant avec embeds Discord  
✅ Filtrage configurable des événements (issues, pull requests, releases, etc.)  
✅ Support des événements : issues, commentaires, pull requests, releases  
✅ Codes couleur selon le type d'action  
✅ Commandes de test et de statut  

## Prérequis

```bash
pip install discord.py aiohttp
```

## Installation

### 1. Créer le bot Discord

1. Va sur le [Portail développeur Discord](https://discord.com/developers/applications)
2. Clique sur "New Application" et donne un nom
3. Va dans l'onglet "Bot" et clique sur "Add Bot"
4. Active les **Privileged Gateway Intents** :
   - Presence Intent
   - Server Members Intent
   - Message Content Intent
5. Copie le token du bot

### 2. Inviter le bot sur ton serveur

Utilise cette URL (remplace `CLIENT_ID` par l'ID de ton application) :

```
https://discord.com/oauth2/authorize?client_id=CLIENT_ID&permissions=2048&scope=bot
https://discord.com/oauth2/authorize?client_id=1433878125330305054&permissions=2048&integration_type=0&scope=bot
```

Permissions requises : **Send Messages** (2048)

### 3. Obtenir l'ID du canal Discord

1. Active le mode développeur Discord : Paramètres → Apparence → Mode développeur
2. Fais un clic droit sur le canal où tu veux recevoir les notifications
3. Clique sur "Copier l'identifiant du salon"

## Code du bot

```python

```

## Configuration dans Gitea

### 1. Exposer le bot sur Internet (si Gitea est sur un autre serveur)

Si ton instance Gitea n'est pas sur le même réseau local, tu dois exposer le serveur webhook :

**Option A : Utiliser ngrok (pour les tests)**
```bash
ngrok http 8000
```

Copie l'URL HTTPS fournie (ex: `https://abc123.ngrok.io`)

**Option B : Configurer un reverse proxy (production)**

Exemple avec Nginx :
```nginx
location /gitea-webhook {
    proxy_pass http://localhost:8000/gitea;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
}
```

### 2. Créer le webhook dans Gitea

1. Va dans ton dépôt Gitea → **Settings** → **Webhooks**
2. Clique sur **Add Webhook** → **Gitea**
3. Configure :
   - **URL cible** : `http://ton-serveur:8000/gitea` (ou l'URL ngrok/reverse proxy)
   - **Méthode HTTP** : POST
   - **Type de contenu** : application/json
   - **Secret** : (optionnel, tu peux ajouter une vérification dans le code)
   - **Événements** : Sélectionne les événements que tu veux surveiller
     - ✅ Issues
     - ✅ Issue Comment
     - ✅ Pull Request
     - ✅ Release
4. Clique sur **Add Webhook**

### 3. Tester le webhook

Dans Gitea, clique sur ton webhook puis sur le bouton **Test Delivery** pour envoyer un événement test.

## Utilisation

### Lancer le bot

```bash
python gitea_discord_bot.py
```

Tu devrais voir :
```
✅ Bot connecté en tant que MonBot#1234
📋 ID du bot: 123456789
🔗 Événements surveillés: ['issues', 'issue_comment', 'pull_request', 'release']
🌐 Serveur webhook démarré sur http://0.0.0.0:8000/gitea
```

### Commandes Discord disponibles

- `!ping` - Teste si le bot répond
- `!webhook_status` - Affiche la configuration du serveur webhook

## Personnalisation

### Modifier les événements surveillés

Dans la configuration, change les valeurs à `True` ou `False` :

```python
ENABLED_EVENTS = {
    "issues": True,           # Créer/fermer des issues
    "issue_comment": True,    # Commentaires sur les issues
    "pull_request": True,     # Pull requests
    "push": False,            # Pushs de code (peut être verbeux)
    "release": True,          # Nouvelles releases
    "repository": False,      # Événements du repo (création, fork, etc.)
}
```

### Ajouter d'autres types d'événements

Pour gérer les pushs, ajoute cette fonction :

```python
def create_push_embed(data):
    """Crée un embed Discord pour les pushs"""
    repository = data.get("repository", {})
    commits = data.get("commits", [])
    pusher = data.get("pusher", {})
    ref = data.get("ref", "").split("/")[-1]  # Branche
    
    embed = discord.Embed(
        title=f"📤 {len(commits)} commit(s) sur {ref}",
        url=data.get("compare_url"),
        color=COLORS["push"]
    )
    
    embed.set_author(
        name=f"{repository.get('full_name')}",
        icon_url=repository.get("owner", {}).get("avatar_url")
    )
    
    # Afficher les 5 derniers commits
    commits_text = "\n".join([
        f"`{commit['id'][:7]}` {commit['message'][:50]}"
        for commit in commits[:5]
    ])
    
    embed.add_field(name="Commits", value=commits_text or "Aucun commit", inline=False)
    embed.add_field(name="Par", value=pusher.get("login"), inline=True)
    
    return embed
```

Puis ajoute dans `handle_webhook()` :

```python
elif event_type == "push":
    embed = create_push_embed(data)
```

### Utiliser des canaux différents selon l'événement

```python
CHANNELS = {
    "issues": 123456789,
    "pull_request": 987654321,
    "release": 111222333,
}

# Dans handle_webhook(), remplace :
channel = bot.get_channel(CHANNELS.get(event_type, DISCORD_CHANNEL_ID))
```

## Déploiement en production

### Avec systemd (Linux)

Crée `/etc/systemd/system/gitea-discord-bot.service` :

```ini
[Unit]
Description=Gitea Discord Bot
After=network.target

[Service]
Type=simple
User=ton-utilisateur
WorkingDirectory=/chemin/vers/bot
ExecStart=/usr/bin/python3 /chemin/vers/bot/gitea_discord_bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Puis :
```bash
sudo systemctl daemon-reload
sudo systemctl enable gitea-discord-bot
sudo systemctl start gitea-discord-bot
sudo systemctl status gitea-discord-bot
```

### Avec Docker

Crée un `Dockerfile` :

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY gitea_discord_bot.py .

CMD ["python", "gitea_discord_bot.py"]
```

Et `requirements.txt` :
```
discord.py>=2.3.2
aiohttp>=3.9.0
```

Build et run :
```bash
docker build -t gitea-discord-bot .
docker run -d --name gitea-discord-bot -p 8000:8000 gitea-discord-bot
```

## Sécurité

### Ajouter une vérification de secret

Dans Gitea, configure un secret dans le webhook. Puis ajoute dans le code :

```python
WEBHOOK_SECRET = "ton_secret_ici"

async def handle_webhook(request):
    # Vérifier le secret
    signature = request.headers.get("X-Gitea-Signature")
    if signature:
        import hmac
        import hashlib
        
        body = await request.read()
        expected = hmac.new(
            WEBHOOK_SECRET.encode(),
            body,
            hashlib.sha256
        ).hexdigest()
        
        if signature != expected:
            return web.Response(text="Invalid signature", status=403)
    
    # Suite du code...
```

## Dépannage

### Le bot ne reçoit pas les webhooks

1. Vérifie que le bot est bien démarré et que le serveur écoute sur le bon port
2. Vérifie que Gitea peut atteindre l'URL du webhook (teste avec `curl`)
3. Regarde les logs dans Gitea : Settings → Webhooks → Ton webhook → Recent Deliveries

### Les messages ne s'affichent pas sur Discord

1. Vérifie que le bot a les permissions "Send Messages" dans le canal
2. Vérifie que l'ID du canal est correct
3. Regarde les logs du bot pour les erreurs

### Le bot se déconnecte

Si tu es derrière un proxy ou un firewall, assure-toi que les connexions WebSocket vers Discord ne sont pas bloquées.

## Extensions possibles

- Ajouter des réactions automatiques aux messages
- Créer des threads Discord pour chaque issue
- Envoyer des résumés quotidiens/hebdomadaires
- Intégrer avec d'autres services (Jira, Slack, etc.)
- Ajouter des commandes pour interagir avec Gitea depuis Discord

## Support

Pour toute question ou problème, consulte :
- [Documentation Discord.py](https://discordpy.readthedocs.io/)
- [Documentation Gitea Webhooks](https://docs.gitea.com/usage/webhooks)
- [API Discord Webhooks](https://discord.com/developers/docs/resources/webhook)
