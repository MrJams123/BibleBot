import datetime
from zoneinfo import ZoneInfo
import logging

from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

# Import from our new shared library
from bible_api import get_verse_of_the_day, get_random_verse

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

TELEGRAM_TOKEN = '8883551983:AAEZ6w8ByzdO7TXNjggWpxw708wAafbLVzI'
TELEGRAM_CHAT_ID = -1003923236059

def parse_time_input(time_str: str):
    try:
        hour, minute = map(int, time_str.split(':'))
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            return datetime.time(hour=hour, minute=minute, tzinfo=ZoneInfo("America/New_York"))
    except Exception:
        pass
    return None

async def tg_send_verse(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text, reference, version = await get_random_verse()
    if text:
        try:
            await update.message.reply_text(
                f"🎲 <b>Random Verse</b>\n\n{text}\n\n— <b>{reference}</b> ({version})",
                parse_mode='HTML'
            )
        except Exception as e:
            logger.error(f"Telegram API Error: {e}")
    else:
        await update.message.reply_text("Sorry, I couldn't fetch a verse right now!")

async def telegram_daily_verse(context: ContextTypes.DEFAULT_TYPE):
    logger.info("Running automated TELEGRAM daily_verse task...")
    text, reference, version = await get_verse_of_the_day()
    if text:
        try:
            await context.bot.send_message(
                chat_id=TELEGRAM_CHAT_ID, 
                text=f"📖 <b>Verse of the Day</b>\n\n{text}\n\n— <b>{reference}</b> ({version})", 
                parse_mode='HTML'
            )
            logger.info("SUCCESS: Daily Verse sent to Telegram!")
        except Exception as e:
            logger.error(f"Failed to send to Telegram: {e}")

async def tg_set_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args or len(context.args) == 0:
        await update.message.reply_text("❌ Please provide a time. Usage: `/settime 14:30`")
        return
        
    time_str = context.args[0]
    new_time = parse_time_input(time_str)
    
    if new_time:
        # Remove the existing scheduled job
        current_jobs = context.job_queue.get_jobs_by_name('daily_verse')
        for job in current_jobs:
            job.schedule_removal()
        
        # Schedule the new one natively
        context.job_queue.run_daily(
            telegram_daily_verse, 
            time=new_time, 
            name='daily_verse'
        )
        await update.message.reply_text(f"✅ The Telegram Daily Verse is now scheduled for <b>{time_str} EST/EDT</b>.", parse_mode='HTML')
        logger.info(f"Telegram daily verse time updated to {time_str}.")
    else:
        await update.message.reply_text("❌ Invalid time format. Please use a 24-hour HH:MM format (e.g., `/settime 14:30`).")

async def tg_test(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Calculate exactly 2 minutes from now
    now = datetime.datetime.now(ZoneInfo("America/New_York"))
    test_time = (now + datetime.timedelta(minutes=2)).time()
    
    # Remove the existing scheduled job
    current_jobs = context.job_queue.get_jobs_by_name('daily_verse')
    for job in current_jobs:
        job.schedule_removal()
    
    # Schedule the new test job natively
    context.job_queue.run_daily(
        telegram_daily_verse, 
        time=test_time, 
        name='daily_verse'
    )
    
    # Log silently without sending a message to Telegram
    user = update.effective_user.username or update.effective_user.first_name
    logger.info(f"Test command invoked by {user}. Telegram daily verse time temporarily set to {test_time.strftime('%H:%M:%S')}.")

if __name__ == "__main__":
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    
    app.add_handler(CommandHandler("verse", tg_send_verse))
    app.add_handler(CommandHandler("settime", tg_set_time))
    app.add_handler(CommandHandler("test", tg_test))
    
    # Initialize the default 9:00 AM schedule on startup
    initial_time = datetime.time(hour=9, minute=0, tzinfo=ZoneInfo("America/New_York"))
    app.job_queue.run_daily(telegram_daily_verse, time=initial_time, name='daily_verse')
    
    logger.info("Starting Telegram Bot...")
    app.run_polling()