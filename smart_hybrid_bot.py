# smart_hybrid_bot.py
import os
import re
import asyncio
import sqlite3
from datetime import datetime, timedelta
from telethon import TelegramClient, events
from dotenv import load_dotenv
import openai
import json

load_dotenv()

# ====== CONFIG ======
API_ID = int(os.getenv("API_ID"))
API_HASH = os.getenv("API_HASH")
PHONE = os.getenv("PHONE")  # or bot token

OPENAI_KEY = os.getenv("OPENAI_API_KEY")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
LLM_BATCH_ENABLED = os.getenv("LLM_BATCH_ENABLED", "1") == "1"
LLM_BATCH_MAX = int(os.getenv("LLM_BATCH_MAX", "6"))
LLM_BATCH_WEIGHT = float(os.getenv("LLM_BATCH_WEIGHT", "1.0"))

# ====== CHANNELS & TARGET ======
CHANNELS = [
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

TARGET_CHANNEL = "@DDSTIPS"

DATABASE = "tips.db"

# ====== OPENAI SETUP ======
if OPENAI_KEY:
    openai.api_key = OPENAI_KEY

# ====== TELETHON CLIENT ======
client = TelegramClient("smart_hybrid_session", API_ID, API_HASH)

# ====== DATABASE ======
def init_db():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS tips (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 raw_text TEXT,
                 action TEXT,
                 entry TEXT,
                 sl TEXT,
                 targets TEXT,
                 underlying TEXT,
                 strike TEXT,
                 cepe TEXT,
                 score REAL,
                 dedup_hash TEXT,
                 timestamp DATETIME
                 )""")
    c.execute("""CREATE TABLE IF NOT EXISTS posted (
                 tip_id INTEGER,
                 posted_at DATETIME
                 )""")
    conn.commit()
    conn.close()

# ====== UTILITY FUNCTIONS ======
def hash_tip(text):
    return str(abs(hash(text)))

def parse_tip(raw_text):
    action = re.search(r'\b(BUY|SELL)\b', raw_text, re.I)
    entry = re.search(r'entry[:\s]*([\d\.]+)', raw_text, re.I)
    sl = re.search(r'sl[:\s]*([\d\.]+)', raw_text, re.I)
    targets = re.findall(r'target[:\s]*([\d\.]+)', raw_text, re.I)
    underlying = re.search(r'(NIFTY|BANKNIFTY|\b[A-Z]{2,5}\b)', raw_text)
    cepe = re.search(r'\b(CE|PE)\b', raw_text)
    return {
        "raw_text": raw_text,
        "action": action.group(0).upper() if action else None,
        "entry": entry.group(1) if entry else None,
        "sl": sl.group(1) if sl else None,
        "targets": ",".join(targets) if targets else None,
        "underlying": underlying.group(0) if underlying else None,
        "strike": None,
        "cepe": cepe.group(0) if cepe else None,
    }

def compute_score(parsed):
    score = 0.0
    if parsed["entry"] and parsed["sl"] and parsed["targets"]:
        score += 5
    if parsed["action"] in ["BUY","SELL"]:
        score += 2
    return score

# ====== LLM HELPERS ======
def build_llm_prompt_for_batch(candidates):
    parts = ["Rate each tip for trading-worthiness 0.0-1.0, output JSON list [{id, confidence, reason}]."]
    parts.append("Signals:")
    for c in candidates:
        text = c.get("raw_text","").replace("\n"," ")[:300]
        parts.append(f"- id:{c['id']}; action:{c.get('action')}; entry:{c.get('entry') or ''}; sl:{c.get('sl') or ''}; targets:{c.get('targets') or ''}; underlying:{c.get('underlying') or ''}; cepe:{c.get('cepe') or ''}; text:\"{text}\"")
    return "\n".join(parts)

def call_openai_chat_sync(prompt):
    resp = openai.ChatCompletion.create(
        model=LLM_MODEL,
        messages=[{"role":"user","content":prompt}],
        max_tokens=200,
        temperature=0.0
    )
    return resp

async def llm_score_batch(candidates):
    if not OPENAI_KEY or not LLM_BATCH_ENABLED or not candidates:
        return {c["id"]: 0.0 for c in candidates}
    prompt = build_llm_prompt_for_batch(candidates[:LLM_BATCH_MAX])
    try:
        resp = await asyncio.to_thread(call_openai_chat_sync, prompt)
        text = resp["choices"][0]["message"]["content"].strip()
        parsed = json.loads(text)
        out = {}
        for item in parsed:
            tid = int(item.get("id"))
            conf = float(item.get("confidence",0.0))
            out[tid] = max(0.0,min(1.0,conf))
        return out
    except Exception as e:
        print("LLM batch error:", e)
        return {c["id"]:0.0 for c in candidates}

# ====== LISTENER ======
@client.on(events.NewMessage(chats=CHANNELS))
async def new_message_listener(event):
    raw_text = event.message.message
    parsed = parse_tip(raw_text)
    parsed["score"] = compute_score(parsed)
    parsed["dedup_hash"] = hash_tip(parsed["raw_text"])
    parsed["timestamp"] = datetime.now()

    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("SELECT id FROM tips WHERE dedup_hash=?", (parsed["dedup_hash"],))
    if not c.fetchone():
        c.execute("""INSERT INTO tips (raw_text, action, entry, sl, targets, underlying, strike, cepe, score, dedup_hash, timestamp)
                     VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                  (parsed["raw_text"], parsed["action"], parsed["entry"], parsed["sl"], parsed["targets"],
                   parsed["underlying"], parsed["strike"], parsed["cepe"], parsed["score"], parsed["dedup_hash"], parsed["timestamp"]))
        conn.commit()
    conn.close()

# ====== SCHEDULER ======
async def scheduler_loop():
    windows = [
        ("09:20","09:45",2),
        ("09:45","10:30",2),
        ("10:30","12:00",2)
    ]
    while True:
        now = datetime.now()
        for start_str,end_str,take in windows:
            start = datetime.strptime(start_str,"%H:%M").time()
            end = datetime.strptime(end_str,"%H:%M").time()
            if start <= now.time() <= end:
                await process_window(take)
        await asyncio.sleep(30)

async def process_window(take):
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("SELECT * FROM tips ORDER BY timestamp DESC")
    rows = c.fetchall()
    candidates = []
    for row in rows:
        tip = dict(zip([d[0] for d in c.description], row))
        candidates.append(tip)
    conn.close()

    if not candidates:
        return

    llm_map = await llm_score_batch(candidates)
    for c in candidates:
        base = c.get("score",0.0)
        llm_conf = llm_map.get(c["id"],0.0)
        c["combined_score"] = round(base + LLM_BATCH_WEIGHT*llm_conf,4)

    final_tips = sorted(candidates, key=lambda x:(x["combined_score"],x["score"]),reverse=True)[:take]

    for tip in final_tips:
        await post_tip(tip)
        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()
        c.execute("INSERT INTO posted (tip_id, posted_at) VALUES (?,?)",(tip["id"],datetime.now()))
        conn.commit()
        conn.close()

async def post_tip(tip):
    msg = f"**{tip['action']} {tip['underlying']} {tip['cepe'] or ''}**\nEntry: {tip['entry']}\nSL: {tip['sl']}\nTargets: {tip['targets']}\n\n💡 Parsed & filtered by SmartHybridBot"
    await client.send_message(TARGET_CHANNEL, msg)

# ====== MAIN ======
async def main():
    await client.start(PHONE)
    print("✅ Logged in successfully!")
    init_db()
    print("Scheduler running...")
    await scheduler_loop()

if __name__ == "__main__":
    asyncio.run(main())
