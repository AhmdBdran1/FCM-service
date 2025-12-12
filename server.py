from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
import firebase_admin
from firebase_admin import credentials, auth, messaging

# Initialize Firebase Admin SDK
cred = credentials.Certificate("service-account.json")
firebase_admin.initialize_app(cred)

# Allowed users
ALLOWED_USERS = {
    "cwlnOG7qcnSfLdvdSNytI70ylM23",
    "R1tEtrz19Kdbt4SCqxkdFgrDhsM2",
    "Tx7heo2wh4WkWbkVH02CubYkKf43"
}

app = FastAPI()

class NotificationRequest(BaseModel):
    title: str
    body: str
    topic: str = "all"



class TokenNotificationRequest(BaseModel):
    title: str
    body: str
    fcm_token: str

@app.post("/send")
async def send_notification(request: NotificationRequest,
                            authorization: str = Header(None)):

    # extract token
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing token")

    id_token = authorization.split(" ")[1]

    # verify token
    try:
        print(f"Attempting to verify token: {id_token[:20]}...")
        decoded = auth.verify_id_token(id_token)
        uid = decoded["uid"]
        print(f"Token verified successfully. UID: {uid}")
    except Exception as e:
        print(f"Token verification failed: {type(e).__name__}: {str(e)}")
        raise HTTPException(status_code=401, detail="Invalid token")

    # check allowed users
    print(f"Checking if UID {uid} is in allowed users...")
    if uid not in ALLOWED_USERS:
        raise HTTPException(status_code=403, detail="User not allowed")

    # send FCM notification (modern API)
    try:
        message = messaging.Message(
            notification=messaging.Notification(
                title=request.title,
                body=request.body
            ),
            topic=request.topic
        )
        response = messaging.send(message)
        return {"success": True, "message_id": response}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/send-to-token")
async def send_to_specific_user(request: TokenNotificationRequest,
                                authorization: str = Header(None)):

    # extract & verify token (same as your existing logic)
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing token")

    id_token = authorization.split(" ")[1]

    try:
        decoded = auth.verify_id_token(id_token)
        uid = decoded["uid"]
    except:
        raise HTTPException(status_code=401, detail="Invalid token")

    # check that the caller is admin
    if uid not in ALLOWED_USERS:
        raise HTTPException(status_code=403, detail="User not allowed")

    # send notification directly to device token
    try:
        message = messaging.Message(
            notification=messaging.Notification(
                title=request.title,
                body=request.body
            ),
            token=request.fcm_token
        )
        response = messaging.send(message)
        return {"success": True, "message_id": response}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) 
