import os
import json
import razorpay
from dotenv import load_dotenv
from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel

load_dotenv()  # .env file se credentials load karega

app = FastAPI()

KEY_ID = os.getenv("RZP_KEY_ID")
KEY_SECRET = os.getenv("RZP_KEY_SECRET")
WEBHOOK_SECRET = os.getenv("RZP_WEBHOOK_SECRET")

client = razorpay.Client(auth=(KEY_ID, KEY_SECRET))

paid_orders = set()  # testing ke liye, server restart pe clear ho jayega

class OrderRequest(BaseModel):
    amount: int
    tg_user_id: int

@app.post("/create-link")
async def create_link(req: OrderRequest):
    link_data = {
        "amount": req.amount * 100,
        "currency": "INR",
        "description": f"Payment from TG User {req.tg_user_id}",
        "reference_id": str(req.tg_user_id),
        "notify": {"sms": False, "email": False},
        "reminder_enable": False,
    }
    try:
        link = client.payment_link.create(link_data)
        return {"url": link["short_url"], "link_id": link["id"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/webhook")
async def webhook(request: Request):
    body = await request.body()
    signature = request.headers.get("X-Razorpay-Signature")
    if not signature:
        raise HTTPException(status_code=400, detail="Missing signature")
    try:
        client.utility.verify_webhook_signature(
            body.decode('utf-8'), signature, WEBHOOK_SECRET
        )
    except razorpay.errors.SignatureVerificationError:
        raise HTTPException(status_code=403, detail="Invalid signature")

    event = json.loads(body)
    if event.get("event") == "payment_link.paid":
        link_entity = event["payload"]["payment_link"]["entity"]
        tg_user_id = int(link_entity.get("reference_id", 0))
        if tg_user_id:
            paid_orders.add(tg_user_id)
            print(f"Payment received for TG User: {tg_user_id}")

    return {"status": "ok"}

@app.get("/check-paid/{tg_user_id}")
async def check_paid(tg_user_id: int):
    return {"paid": tg_user_id in paid_orders}
