import os
from telethon import TelegramClient
from dotenv import load_dotenv

# -----------------------------
# Load variables from .env file
# -----------------------------
load_dotenv()

API_ID = int(os.getenv("API_ID"))
API_HASH = os.getenv("API_HASH")
PHONE = os.getenv("PHONE_NUMBER")  # ध्यान रहे .env में PHONE_NUMBER लिखा है

# -----------------------------
# Create the client
# -----------------------------
client = TelegramClient("session_name", API_ID, API_HASH)

# -----------------------------
# List of channels
# -----------------------------
channels = [
    "FinancialIndependenceServices",
    "StockboxTrading",
    "THETAGAINERS",
    "BullsStrategy",
    "TRADINGCAFEINDIA",
    "HarshBhagat",
    "VijayWealthAdvisor",
    "SharesNservices",
    "way2laabh",
    "IntradayNiftyCalls",
    "StockMarketAccountHandling",
    "MehtaIsBack",
    "DemateAccountHandling",
    "UshasAnalysis",
    "ManishPatelWealthStock",
    "TradeLikeBerlin",
    "StockBurnerOfficial",
    "ProfitsEveryday",
    "Equity99",
    "STOCKGAINERSS",
    "way2laabh02",
    "joinstocktime",
    "NiftyFnOofficial",
    "Banknifty_specials"
]

# -----------------------------
# Main logic
# -----------------------------
async def main():
    print("✅ Logged in successfully!")

    for channel in channels:
        try:
            entity = await client.get_entity(channel)
            print(f"\n🔹 Fetching messages from: {channel}")
            
            async for message in client.iter_messages(entity, limit=5):  # कितने messages चाहिए limit बदल ले
                if message.text:
                    print(f"  👉 {message.text[:80]}")  # सिर्फ पहले 80 characters दिखा रहा हूँ

        except Exception as e:
            print(f"❌ Error fetching {channel}: {e}")

# -----------------------------
# Run
# -----------------------------
if __name__ == "__main__":
    with client:
        client.loop.run_until_complete(main())
