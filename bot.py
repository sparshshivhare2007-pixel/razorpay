import asyncio, aiohttp, os
from dotenv import load_dotenv
from telethon import TelegramClient, events

load_dotenv()
bot = TelegramClient('bot_session', int(os.getenv("API_ID")), os.getenv("API_HASH"))
SERVER = "http://127.0.0.1:8000"

@bot.on(events.NewMessage(pattern='/pay'))
async def pay(event):
    uid = event.sender_id
    await event.respond("Amount likhein (₹):")
    try:
        reply = await bot.wait_for(events.NewMessage(from_users=uid), timeout=60)
        amt = int(reply.raw_text.strip())
    except:
        return await event.respond("Galat input ya timeout. /pay dobara bhejein.")

    async with aiohttp.ClientSession() as s:
        async with s.post(f"{SERVER}/create-link", json={"amount": amt, "tg_user_id": uid}) as r:
            if r.status != 200:
                return await event.respond("Server error.")
            data = await r.json()

    await event.respond(f"💳 Payment Link:\n{data['url']}\n\nPayment ke baad confirm ho jayega.")

    for _ in range(40):
        await asyncio.sleep(3)
        async with aiohttp.ClientSession() as s:
            async with s.get(f"{SERVER}/check/{uid}") as r:
                if (await r.json()).get("paid"):
                    return await event.respond("✅ Payment safal! Shukriya.")
    await event.respond("Timeout. Agar paisa kata hai toh support se contact karein.")

async def main():
    await bot.start(bot_token=os.getenv("BOT_TOKEN"))
    print("Bot chal raha hai...")
    await bot.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())
