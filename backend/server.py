from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from typing import Dict, Any
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI()

app.add_middleware(
	CORSMiddleware,
	allow_origins=[
		"http://localhost:3000",
		"http://192.168.1.101:3000",
		"http://localhost:8000",
		"http://192.168.1.101:8000",
	],
	allow_credentials=True,
	allow_methods=["*"],
	allow_headers=["*"],
)

# userId -> base64 public key (SPKI)
public_keys: Dict[str, str] = {}

# userId -> websocket
clients: Dict[str, WebSocket] = {}

@app.post("/keys/{user_id}")
async def register_key(user_id: str, payload: Dict[str, Any]):
    # payload: { "publicKeySpkiB64": "..." }
    public_keys[user_id] = payload["publicKeySpkiB64"]
    return {"ok": True}

@app.get("/keys/{user_id}")
async def get_key(user_id: str):
    return {"publicKeySpkiB64": public_keys.get(user_id)}

@app.websocket("/ws/{user_id}")
async def ws(user_id: str, ws: WebSocket):
    await ws.accept()
    clients[user_id] = ws    
    
    try:
        while True:
            msg = await ws.receive_json()
            print(msg)
            # msg example:
            # {
            #   "to": "bob",
            #   "from": "alice",
            #   "iv": "...",
            #   "ciphertext": "...",
            #   "wrappedKey": "...",   # for direct or per-user group wrap
            #   "groupId": null
            # }
            to = msg.get("to")
            if to in clients:
                await clients[to].send_json(msg)
    except WebSocketDisconnect:
        clients.pop(user_id, None)

