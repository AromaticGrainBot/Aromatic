import os, re
from fastapi import FastAPI, Request
import httpx

TELEGRAM_TOKEN = '8442113396:AAEA8GR6lSVTg_y5x6ohAqj_DevsIx7-L-g'
API = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"
ADMIN_CHAT_ID = 0

app = FastAPI()
COMPANIES = set()

async def send(chat_id, text):
    async with httpx.AsyncClient() as c:
        await c.post(f"{API}/sendMessage", json={"chat_id": chat_id, "text": text})

def normalize(s):
    s = s.strip().lower()
    if "@" in s:
        return s
    return re.sub(r"^www\.", "", s)

def is_duplicate(email):
    key = normalize(email)
    if key in COMPANIES:
        return True
    COMPANIES.add(key)
    return False

@app.get("/")
def health():
    return {"ok": True}

@app.post("/tg/webhook")
async def webhook(req: Request):
    global ADMIN_CHAT_ID
    data = await req.json()
    msg = data.get("message") or data.get("edited_message") or {}
    chat = msg.get("chat", {})
    chat_id = chat.get("id")
    text = (msg.get("text") or "").strip()

    if not chat_id or not text:
        return {"ok": True}

    if text.startswith("/start"):
        await send(chat_id, "👋 Welcome to AromaticGrain Global Trade Bot!\nUse /rfq for format or type your RFQ line.")
        return {"ok": True}

    if text.startswith("/whoami"):
        if not ADMIN_CHAT_ID:
            ADMIN_CHAT_ID = chat_id
            await send(chat_id, f"You are admin now (chat_id={chat_id}).")
        else:
            await send(chat_id, f"Your chat_id: {chat_id}")
        return {"ok": True}

    if text.startswith("/rfq"):
        await send(chat_id, "Format:\nProduct | Origin | Quantity | Destination | Email")
        return {"ok": True}

    if "|" in text:
        parts = [p.strip() for p in text.split("|")]
        if len(parts) >= 5:
            prod, origin, qty, dest, email = parts[:5]
            dup = is_duplicate(email)
            await send(chat_id, "✅ RFQ received.")
            if ADMIN_CHAT_ID:
                note = f"RFQ: {prod} from {origin} → {dest} ({email})"
                if dup:
                    note += " ⚠️ DUPLICATE"
                await send(ADMIN_CHAT_ID, note)
        return {"ok": True}

    await send(chat_id, "Send /rfq or line: Product | Origin | Qty | Destination | Email")
    return {"ok": True}
