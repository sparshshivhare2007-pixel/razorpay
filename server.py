import os, json, hmac, hashlib, razorpay
from dotenv import load_dotenv
from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel

load_dotenv()
app = FastAPI()

client = razorpay.Client(auth=(os.getenv("RZP_KEY_ID"), os.getenv("RZP_KEY_SECRET")))
WEBHOOK_SECRET = os.getenv("RZP_WEBHOOK_SECRET")
paid_users = set()

class OrderReq(BaseModel):
    amount: int
    tg_user_id: int

@app.post("/create-link")
async def create_link(req: OrderReq):
    link = client.payment_link.create({
        "amount": req.amount * 100,
        "currency": "INR",
        "description": f"Payment from TG {req.tg_user_id}",
        "reference_id": str(req.tg_user_id),
        "notify": {"sms": False, "email": False},
    })
    return {"url": link["short_url"]}

@app.post("/webhook")
async def webhook(request: Request):
    body = await request.body()
    sig = request.headers.get("X-Razorpay-Signature")
    expected = hmac.new(WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, sig):
        raise HTTPException(400, "Invalid signature")
    event = json.loads(body)
    if event.get("event") == "payment_link.paid":
        tg_id = int(event["payload"]["payment_link"]["entity"]["reference_id"])
        paid_users.add(tg_id)
        print(f"Payment received: {tg_id}")
    return {"status": "ok"}

@app.get("/check/{tg_user_id}")
async def check(tg_user_id: int):
    return {"paid": tg_user_id in paid_users}
