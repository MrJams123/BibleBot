import discord
from discord.ext import commands, tasks
import datetime
from zoneinfo import ZoneInfo
import logging

# Import from our new shared library
from bible_api import get_verse_of_the_day, get_random_verse

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

DISCORD_TOKEN = "MTUzNDc1NTEzMjkxMzM1Njg0MQ.GK_27N.RGtLlUbVKZ8u7EE5fOeLvGz5w6_DOM7h_cdtn0"
DISCORD_CHANNEL_ID = 944300358224740393

discord_target_time = datetime.time(hour=9, minute=0, tzinfo=ZoneInfo("America/New_York"))

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

def parse_time_input(time_str: str):
    try:
        hour, minute = map(int, time_str.split(':'))
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            return datetime.time(hour=hour, minute=minute, tzinfo=ZoneInfo("America/New_York"))
    except Exception:
        pass
    return None

def is_correct_time(target_time: datetime.time):
    now = datetime.datetime.now(ZoneInfo("America/New_York"))
    now_mins = now.hour * 60 + now.minute
    target_mins = target_time.hour * 60 + target_time.minute
    
    diff = abs(now_mins - target_mins)
    if diff > 720: 
        diff = 1440 - diff
        
    return diff <= 2

@bot.command(name="verse")
async def discord_send_verse(ctx):
    text, reference, version = await get_random_verse()
    if text:
        await ctx.send(f"🎲 **Random Verse**\n\n{text}\n\n— **{reference}** ({version})")
    else:
        await ctx.send("Sorry, I couldn't fetch a verse right now!")

@bot.command(name="settime")
async def discord_set_time(ctx, time_str: str):
    global discord_target_time
    new_time = parse_time_input(time_str)
    
    if new_time:
        discord_target_time = new_time
        discord_daily_verse.change_interval(time=new_time)
        discord_daily_verse.restart()
        await ctx.send(f"✅ The Discord Daily Verse is now specifically scheduled for **{time_str} EST/EDT**.")
        logger.info(f"Discord daily verse time updated to {time_str}.")
    else:
        await ctx.send("❌ Invalid time format. Please use a 24-hour HH:MM format (e.g., `!settime 14:30`).")

@tasks.loop(time=discord_target_time)
async def discord_daily_verse():
    if not is_correct_time(discord_target_time):
        return

    logger.info("Running automated DISCORD daily_verse task...")
    text, reference, version = await get_verse_of_the_day()
    if text:
        channel = bot.get_channel(DISCORD_CHANNEL_ID)
        if channel:
            try:
                await channel.send(f"📖 **Verse of the Day**\n\n{text}\n\n— **{reference}** ({version})")
                logger.info("SUCCESS: Daily Verse sent to Discord!")
            except Exception as e:
                logger.error(f"Failed to send to Discord channel: {e}")

@bot.command(name="test")
async def discord_test_time(ctx):
    global discord_target_time
    
    # Calculate exactly 2 minutes from now
    now = datetime.datetime.now(ZoneInfo("America/New_York"))
    test_time = (now + datetime.timedelta(minutes=2)).time()
    
    # Update global time and restart the task
    discord_target_time = test_time
    discord_daily_verse.change_interval(time=test_time)
    discord_daily_verse.restart()
    
    # Log silently without sending a message to Discord
    logger.info(f"Test command invoked by {ctx.author}. Discord daily verse time temporarily set to {test_time.strftime('%H:%M:%S')}.")

@bot.event
async def on_ready():
    logger.info(f'Discord Bot logged in as {bot.user}!')
    if not discord_daily_verse.is_running():
        discord_daily_verse.start()

if __name__ == "__main__":
    bot.run(DISCORD_TOKEN)