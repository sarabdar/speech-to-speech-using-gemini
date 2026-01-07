import os
import json
import asyncio
import base64
import websockets
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def get():
    return FileResponse("index.html")

@app.get("/audio-processor.js")
async def get_audio_processor():
    return FileResponse("audio-processor.js")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = "models/gemini-2.0-flash-exp"
GEMINI_WS_URL = f"wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1alpha.GenerativeService.BidiGenerateContent?key={GEMINI_API_KEY}"

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    
    try:
        async with websockets.connect(GEMINI_WS_URL) as gemini_ws:
            # Send setup message
            setup_msg = {
                "setup": {
                    "model": GEMINI_MODEL,
                    "generation_config": {
                        "response_modalities": ["audio"]
                    }
                }
            }
            await gemini_ws.send(json.dumps(setup_msg))
            
            # Wait for setup completion
            setup_response = await gemini_ws.recv()
            print(f"Gemini Setup Response: {setup_response}")

            async def client_to_gemini():
                try:
                    while True:
                        message = await websocket.receive_text()
                        data = json.loads(message)
                        
                        if "realtime_input" in data:
                            # Forward audio data to Gemini
                            await gemini_ws.send(json.dumps(data))
                        elif "setup" in data:
                            # Allow client to override setup if needed
                            await gemini_ws.send(json.dumps(data))
                except Exception as e:
                    print(f"Client to Gemini error: {e}")

            async def gemini_to_client():
                try:
                    async for message in gemini_ws:
                        # Forward Gemini response to client
                        await websocket.send_text(message)
                except Exception as e:
                    print(f"Gemini to Client error: {e}")

            # Run both tasks concurrently
            await asyncio.gather(client_to_gemini(), gemini_to_client())

    except WebSocketDisconnect:
        print("Client disconnected")
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        try:
            await websocket.close()
        except:
            pass

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
