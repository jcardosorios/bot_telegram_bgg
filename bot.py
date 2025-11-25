import os
import logging
import requests
import schedule
import time
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler
import asyncio
import threading

# Load environment variables
load_dotenv()

# Configuration
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
SUBSCRIBERS_FILE = "subscribers.json"

GAMES = [
    {"id": "374982", "name": "Nebula", "slug": "nebula"},
    {"id": "411402", "name": "Whispering Woods", "slug": "whispering-woods"}
]

# Logging setup
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

import re

# ... (imports are fine, need to add re if not present, but I'll add it to the top in a separate edit or just assume it's needed)

def get_game_rank(game_id, game_slug):
    """Fetches the current Board Game Rank for a game from BGG via HTML scraping."""
    url = f"https://boardgamegeek.com/boardgame/{game_id}/{game_slug}"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Referer': 'https://boardgamegeek.com/'
    }
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        
        content = response.text
        
        # Look for "prettyname":"Board Game Rank" ... "rank":"5609"
        match = re.search(r'"prettyname":"Board Game Rank".*?"rank":\s*"?(\d+)"?', content)
        if match:
            return match.group(1)
            
        return "Rank not found."
        
    except Exception as e:
        logger.error(f"Error fetching data for {game_slug}: {e}")
        return f"Error: {e}"

def load_subscribers():
    if os.path.exists(SUBSCRIBERS_FILE):
        with open(SUBSCRIBERS_FILE, "r") as f:
            return set(json.load(f))
    return set()

def save_subscriber(chat_id):
    subscribers = load_subscribers()
    if chat_id not in subscribers:
        subscribers.add(chat_id)
        with open(SUBSCRIBERS_FILE, "w") as f:
            json.dump(list(subscribers), f)
        return True
    return False

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if save_subscriber(chat_id):
        await context.bot.send_message(chat_id=chat_id, text="¡Hola! Te enviaré el ranking de los juegos todos los días a las 8:00 AM.")
    else:
        await context.bot.send_message(chat_id=chat_id, text="Ya estás suscrito. ¡Te avisaré mañana!")
        
    # Send current ranks immediately as a test/confirmation
    message = "Rankings actuales:\n"
    for game in GAMES:
        rank = get_game_rank(game["id"], game["slug"])
        message += f"- {game['name']}: {rank}\n"
        
    await context.bot.send_message(chat_id=chat_id, text=message)

async def send_daily_rank(application):
    """Sends the daily rank to all subscribers."""
    message = "¡Buenos días! 🌞\nRankings de hoy:\n"
    
    for game in GAMES:
        rank = get_game_rank(game["id"], game["slug"])
        message += f"- **{game['name']}**: {rank}\n"
    
    subscribers = load_subscribers()
    for chat_id in subscribers:
        try:
            await application.bot.send_message(chat_id=chat_id, text=message, parse_mode='Markdown')
        except Exception as e:
            logger.error(f"Failed to send message to {chat_id}: {e}")

def run_scheduler(application):
    """Runs the scheduler in a separate thread."""
    # Schedule the job
    # Note: schedule library is synchronous, so we need to wrap the async call
    def job():
        asyncio.run_coroutine_threadsafe(send_daily_rank(application), application.loop)

    schedule.every().day.at("08:00").do(job)
    
    # Also add a test job for 1 minute from now for verification if needed
    # schedule.every(1).minutes.do(job) 

    logger.info("Scheduler started...")
    while True:
        schedule.run_pending()
        time.sleep(1)

if __name__ == '__main__':
    if not BOT_TOKEN or BOT_TOKEN == "your_token_here":
        print("Error: TELEGRAM_BOT_TOKEN not set in .env file.")
        exit(1)

    application = ApplicationBuilder().token(BOT_TOKEN).build()
    
    start_handler = CommandHandler('start', start)
    application.add_handler(start_handler)
    
    # Start the scheduler in a background thread
    scheduler_thread = threading.Thread(target=run_scheduler, args=(application,), daemon=True)
    scheduler_thread.start()
    
    print("Bot is running...")
    application.run_polling()
