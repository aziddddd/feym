# pip install yt_dlp
# pip install discord.py

# Automatically crosspost new Youtube scheduled livestream to DC every 30 mins

import discord
from discord.ext import commands, tasks

import yt_dlp
import json
import os

# Config
YOUTUBE_CHANNEL_URL = "https://www.youtube.com/@eymtv"
DC_TOKEN = os.environ["DC_TOKEN"]
DC_ANNOUNCEMENT_CHANNEL_ID = os.environ["DC_ANNOUNCEMENT_CHANNEL_ID"]

POSTED_FILE = "posted_streams.json"
intents = discord.Intents.default()
bot = commands.Bot(
    command_prefix="!",
    intents=intents,
)

def load_posted_streams():
    if not os.path.exists(POSTED_FILE):
        return set()

    with open(POSTED_FILE) as f:
        return set(json.load(f))

def save_posted_streams(streams):
    with open(POSTED_FILE, "w") as f:
        json.dump(list(streams), f)

def get_scheduled_livestreams():
    """
    Return upcoming YouTube livestreams.
    """
    ydl_opts = {
        "quiet": True,
        "extract_flat": True,
        "playlistend": 20,
    }

    url = f"{YOUTUBE_CHANNEL_URL}/streams"

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(
            url,
            download=False,
        )

    streams = []

    for entry in info.get("entries", []):
        if not entry:
            continue

        # yt-dlp exposes scheduled livestreams as upcoming_live
        if not entry.get("duration"):
            streams.append(
                {
                    "id": entry["id"],
                    "title": entry["title"],
                    "url": f"https://youtube.com/watch?v={entry['id']}",
                }
            )
    return streams

async def announce_streams():
    channel = bot.get_channel(
        DC_ANNOUNCEMENT_CHANNEL_ID
    )

    if channel is None:
        print("Announcement channel not found")
        return

    posted = load_posted_streams()

    streams = get_scheduled_livestreams()

    for stream in streams:
        if stream["id"] in posted:
            continue

        message = (
            "🔴 **Upcoming YouTube Livestream**\n\n"
            f"**{stream['title']}**\n"
            f"Watch here: {stream['url']}"
        )

        await channel.send(message)

        posted.add(stream["id"])

    save_posted_streams(posted)

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")

    # Check every 30 minutes
    announce_streams_loop.start()

@tasks.loop(minutes=30)
async def announce_streams_loop():
    try:
        await announce_streams()
    except Exception as e:
        print(f"Error checking streams: {e}")

@bot.tree.command(
    name="check_streams",
    description="Manually check upcoming YouTube streams",
)
async def check_streams(
    interaction: discord.Interaction,
):
    await announce_streams()

    await interaction.response.send_message(
        "Checked upcoming streams.",
        ephemeral=True,
    )

bot.run(DC_TOKEN)
