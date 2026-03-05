import discord
import os
from dotenv import load_dotenv

load_dotenv()

# Your bot token
TOKEN = os.getenv("DISCORD_BOT_TOKEN")

# Create the bot client
intents = discord.Intents.default()
intents.messages = True
intents.guilds = True
intents.message_content = True  # Required to access message content
client = discord.Client(intents=intents)

# List of category names to scrape (case-sensitive)
# Customize this list with your Discord server's category names
CATEGORIES_TO_SCRAPE = os.getenv("DISCORD_CATEGORIES", "").split(",") if os.getenv("DISCORD_CATEGORIES") else []

# Ensure the output folder exists
output_folder = os.getenv("DISCORD_OUTPUT_DIR", "discord")
if not os.path.exists(output_folder):
    os.makedirs(output_folder)

# Save messages to text files
async def save_channel_messages(channel):
    try:
        messages = []
        async for message in channel.history(limit=None, oldest_first=True):
            messages.append(f"{message.created_at} - {message.author}: {message.content}")

        # Save to a text file in the `discord` folder, named after the channel
        category_folder = os.path.join(output_folder, channel.category.name.replace(" ", "_"))
        if not os.path.exists(category_folder):
            os.makedirs(category_folder)
        
        file_name = os.path.join(category_folder, f"{channel.name}.txt")
        with open(file_name, "w", encoding="utf-8") as f:
            f.write("\n".join(messages))
        
        print(f"Saved messages from channel: {channel.name} in category: {channel.category.name}")
    except Exception as e:
        print(f"Failed to save messages from {channel.name}: {e}")

@client.event
async def on_ready():
    print(f"Logged in as {client.user}")
    guild = discord.utils.get(client.guilds)  # Get the first guild the bot is in
    print(f"Processing guild: {guild.name}")

    # Loop through all text channels in the server
    for channel in guild.text_channels:
        if channel.category and channel.category.name in CATEGORIES_TO_SCRAPE:
            print(f"Processing channel: {channel.name} in category: {channel.category.name}")
            await save_channel_messages(channel)

    # Disconnect after processing
    await client.close()

# Run the bot
client.run(TOKEN)
