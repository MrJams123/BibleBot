import aiohttp
import re
import html
import logging

logger = logging.getLogger(__name__)

async def get_verse_of_the_day():
    logger.info("Attempting to fetch Daily Verse from Bible Gateway...")
    url = "https://www.biblegateway.com/votd/get/?format=json&version=NKJV"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    text = data['votd']['text']
                    reference = data['votd']['reference']
                    
                    clean_text = re.sub('<[^<]+>', '', text)
                    clean_text = html.unescape(clean_text).strip()
                    return clean_text, reference, "NKJV"
                return None, None, None
    except Exception as e:
        logger.error(f"Error fetching Daily Verse: {e}")
        return None, None, None

async def get_random_verse():
    logger.info("Attempting to fetch Random Verse from OurManna...")
    url = "https://beta.ourmanna.com/api/v1/get?format=json&order=random"
    headers = {"accept": "application/json"}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    details = data['verse']['details']
                    return details['text'], details['reference'], details['version']
                return None, None, None
    except Exception as e:
        logger.error(f"Error fetching Random Verse: {e}")
        return None, None, None