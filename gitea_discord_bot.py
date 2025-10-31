import discord
from discord.ext import commands
from aiohttp import web
import asyncio
import json
from datetime import datetime

# Configuration
DISCORD_TOKEN = "TON_TOKEN_DISCORD_BOT"
DISCORD_CHANNEL_ID = 123456789  # ID du canal où poster les messages
WEBHOOK_PORT = 8000  # Port sur lequel le bot écoute les webhooks Gitea
WEBHOOK_PATH = "/gitea"  # Chemin du webhook (ex: http://localhost:8000/gitea)

# Événements Gitea à surveiller (mettre True pour activer)
ENABLED_EVENTS = {
    "issues": True,
    "issue_comment": True,
    "pull_request": True,
    "push": False,
    "release": True,
    "repository": False,
}

# Initialisation du bot Discord
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# Couleurs pour les embeds selon le type d'événement
COLORS = {
    "issues": {
        "opened": 0x2EA043,  # Vert
        "closed": 0x8B5CF6,  # Violet
        "reopened": 0xF59E0B,  # Orange
    },
    "pull_request": {
        "opened": 0x3B82F6,  # Bleu
        "closed": 0x8B5CF6,
        "merged": 0x7C3AED,
    },
    "release": 0xFBBF24,  # Jaune
    "push": 0x6B7280,  # Gris
    "issue_comment": 0x06B6D4,  # Cyan
}


def create_issue_embed(data):
    """Crée un embed Discord pour les événements issues"""
    action = data.get("action")
    issue = data.get("issue", {})
    repository = data.get("repository", {})
    sender = data.get("sender", {})
    
    # Déterminer la couleur selon l'action
    color = COLORS["issues"].get(action, 0x6B7280)
    
    # Créer l'embed
    embed = discord.Embed(
        title=f"Issue #{issue.get('number')}: {issue.get('title')}",
        url=issue.get("html_url"),
        description=issue.get("body", "")[:200] + ("..." if len(issue.get("body", "")) > 200 else ""),
        color=color,
        timestamp=datetime.fromisoformat(issue.get("created_at", "").replace("Z", "+00:00"))
    )
    
    # Informations sur le repository
    embed.set_author(
        name=f"{repository.get('full_name')}",
        icon_url=repository.get("owner", {}).get("avatar_url")
    )
    
    # Action effectuée
    action_text = {
        "opened": "🟢 Ouverte",
        "closed": "🔴 Fermée",
        "reopened": "🟠 Réouverte",
        "edited": "✏️ Modifiée"
    }.get(action, action.capitalize())
    
    embed.add_field(name="Action", value=action_text, inline=True)
    embed.add_field(name="Par", value=sender.get("login"), inline=True)
    
    # Labels si présents
    labels = issue.get("labels", [])
    if labels:
        label_text = ", ".join([f"`{label.get('name')}`" for label in labels])
        embed.add_field(name="Labels", value=label_text, inline=False)
    
    return embed


def create_issue_comment_embed(data):
    """Crée un embed Discord pour les commentaires d'issues"""
    action = data.get("action")
    issue = data.get("issue", {})
    comment = data.get("comment", {})
    repository = data.get("repository", {})
    sender = data.get("sender", {})
    
    embed = discord.Embed(
        title=f"💬 Commentaire sur Issue #{issue.get('number')}",
        url=comment.get("html_url"),
        description=comment.get("body", "")[:300] + ("..." if len(comment.get("body", "")) > 300 else ""),
        color=COLORS["issue_comment"],
        timestamp=datetime.fromisoformat(comment.get("created_at", "").replace("Z", "+00:00"))
    )
    
    embed.set_author(
        name=f"{repository.get('full_name')}",
        icon_url=repository.get("owner", {}).get("avatar_url")
    )
    
    embed.add_field(name="Issue", value=issue.get("title"), inline=False)
    embed.add_field(name="Par", value=sender.get("login"), inline=True)
    embed.add_field(
        name="Action",
        value="💬 Créé" if action == "created" else "✏️ Modifié",
        inline=True
    )
    
    return embed


def create_pull_request_embed(data):
    """Crée un embed Discord pour les pull requests"""
    action = data.get("action")
    pr = data.get("pull_request", {})
    repository = data.get("repository", {})
    sender = data.get("sender", {})
    
    # Déterminer la couleur
    if pr.get("merged"):
        color = COLORS["pull_request"]["merged"]
    else:
        color = COLORS["pull_request"].get(action, 0x6B7280)
    
    embed = discord.Embed(
        title=f"Pull Request #{pr.get('number')}: {pr.get('title')}",
        url=pr.get("html_url"),
        description=pr.get("body", "")[:200] + ("..." if len(pr.get("body", "")) > 200 else ""),
        color=color,
        timestamp=datetime.fromisoformat(pr.get("created_at", "").replace("Z", "+00:00"))
    )
    
    embed.set_author(
        name=f"{repository.get('full_name')}",
        icon_url=repository.get("owner", {}).get("avatar_url")
    )
    
    # Informations sur les branches
    embed.add_field(
        name="Branches",
        value=f"`{pr.get('head', {}).get('ref')}` → `{pr.get('base', {}).get('ref')}`",
        inline=False
    )
    
    # Action
    action_text = {
        "opened": "🟢 Ouverte",
        "closed": "🔴 Fermée" if not pr.get("merged") else "🟣 Mergée",
        "reopened": "🟠 Réouverte",
        "synchronized": "🔄 Synchronisée"
    }.get(action, action.capitalize())
    
    embed.add_field(name="Action", value=action_text, inline=True)
    embed.add_field(name="Par", value=sender.get("login"), inline=True)
    
    return embed


def create_release_embed(data):
    """Crée un embed Discord pour les releases"""
    action = data.get("action")
    release = data.get("release", {})
    repository = data.get("repository", {})
    
    embed = discord.Embed(
        title=f"🚀 Release: {release.get('tag_name')} - {release.get('name')}",
        url=release.get("html_url"),
        description=release.get("body", "")[:300] + ("..." if len(release.get("body", "")) > 300 else ""),
        color=COLORS["release"],
        timestamp=datetime.fromisoformat(release.get("published_at", "").replace("Z", "+00:00"))
    )
    
    embed.set_author(
        name=f"{repository.get('full_name')}",
        icon_url=repository.get("owner", {}).get("avatar_url")
    )
    
    embed.add_field(
        name="Tag",
        value=f"`{release.get('tag_name')}`",
        inline=True
    )
    
    prerelease = "⚠️ Pré-release" if release.get("prerelease") else "✅ Stable"
    embed.add_field(name="Type", value=prerelease, inline=True)
    
    return embed


async def handle_webhook(request):
    """Gère les webhooks reçus de Gitea"""
    try:
        # Lire les données JSON
        data = await request.json()
        
        # Identifier le type d'événement depuis les headers
        event_type = request.headers.get("X-Gitea-Event", "unknown")
        
        print(f"📥 Webhook reçu: {event_type}")
        
        # Vérifier si l'événement est activé
        if event_type not in ENABLED_EVENTS or not ENABLED_EVENTS.get(event_type):
            print(f"⏭️ Événement {event_type} ignoré (désactivé)")
            return web.Response(text="Event ignored", status=200)
        
        # Créer l'embed approprié selon le type d'événement
        embed = None
        
        if event_type == "issues":
            embed = create_issue_embed(data)
        elif event_type == "issue_comment":
            embed = create_issue_comment_embed(data)
        elif event_type == "pull_request":
            embed = create_pull_request_embed(data)
        elif event_type == "release":
            embed = create_release_embed(data)
        
        # Envoyer le message sur Discord
        if embed:
            channel = bot.get_channel(DISCORD_CHANNEL_ID)
            if channel:
                await channel.send(embed=embed)
                print(f"✅ Message envoyé sur Discord")
            else:
                print(f"❌ Canal Discord introuvable: {DISCORD_CHANNEL_ID}")
        
        return web.Response(text="OK", status=200)
        
    except Exception as e:
        print(f"❌ Erreur lors du traitement du webhook: {e}")
        return web.Response(text=f"Error: {str(e)}", status=500)


async def start_webhook_server():
    """Démarre le serveur HTTP pour recevoir les webhooks"""
    app = web.Application()
    app.router.add_post(WEBHOOK_PATH, handle_webhook)
    
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", WEBHOOK_PORT)
    await site.start()
    
    print(f"🌐 Serveur webhook démarré sur http://0.0.0.0:{WEBHOOK_PORT}{WEBHOOK_PATH}")


@bot.event
async def on_ready():
    """Événement déclenché quand le bot est prêt"""
    print(f"✅ Bot connecté en tant que {bot.user}")
    print(f"📋 ID du bot: {bot.user.id}")
    print(f"🔗 Événements surveillés: {[k for k, v in ENABLED_EVENTS.items() if v]}")
    
    # Démarrer le serveur webhook
    await start_webhook_server()


# Commande pour tester le bot
@bot.command(name="ping")
async def ping(ctx):
    """Commande de test"""
    await ctx.send(f"🏓 Pong! Latence: {round(bot.latency * 1000)}ms")


@bot.command(name="webhook_status")
async def webhook_status(ctx):
    """Affiche le statut du serveur webhook"""
    embed = discord.Embed(
        title="📊 Statut du serveur webhook",
        color=0x2EA043
    )
    embed.add_field(
        name="Port",
        value=f"`{WEBHOOK_PORT}`",
        inline=True
    )
    embed.add_field(
        name="Chemin",
        value=f"`{WEBHOOK_PATH}`",
        inline=True
    )
    embed.add_field(
        name="URL complète",
        value=f"`http://localhost:{WEBHOOK_PORT}{WEBHOOK_PATH}`",
        inline=False
    )
    
    events_text = "\n".join([
        f"{'✅' if v else '❌'} `{k}`"
        for k, v in ENABLED_EVENTS.items()
    ])
    embed.add_field(
        name="Événements surveillés",
        value=events_text,
        inline=False
    )
    
    await ctx.send(embed=embed)


# Démarrer le bot
if __name__ == "__main__":
    bot.run(DISCORD_TOKEN)
