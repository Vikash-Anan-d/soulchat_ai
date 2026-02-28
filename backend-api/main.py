from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import asyncio
import httpx
import os

app = FastAPI(title="SoulChat Backend API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

AI_SERVICE_URL = os.getenv("AI_SERVICE_URL", "http://localhost:8001")

class ChatRequest(BaseModel):
    user_id: str
    message: str

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "backend-api"}

async def check_crisis(text: str) -> dict:
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(f"{AI_SERVICE_URL}/detect/crisis", json={"text": text})
            return resp.json()
        except Exception as e:
            print(f"Error checking crisis: {e}")
            return {"is_crisis": False}

async def analyze_emotion(text: str) -> dict:
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(f"{AI_SERVICE_URL}/analyze/emotion", json={"text": text}, timeout=10.0)
            return resp.json()
        except Exception as e:
            print(f"Error analyzing emotion: {e}")
            return {"emotion": "neutral", "confidence": 1.0}

async def retrieve_context(user_id: str, query: str) -> list:
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(f"{AI_SERVICE_URL}/memory/retrieve", json={"user_id": user_id, "query": query}, timeout=10.0)
            return resp.json().get("context", [])
        except Exception as e:
            print(f"Error retrieving context: {e}")
            return []
            
async def store_memory(user_id: str, text: str):
    async with httpx.AsyncClient() as client:
        try:
            # We fire and forget this memory storage
            await client.post(f"{AI_SERVICE_URL}/memory/store", json={"user_id": user_id, "text": text}, timeout=5.0)
        except Exception as e:
            print(f"Error storing memory: {e}")

from google import genai
from dotenv import load_dotenv

# Load environment variables from .env file (if present)
load_dotenv()

# Initialize Gemini Client
try:
    gemini_client = genai.Client()
except Exception as e:
    print(f"Warning: Failed to initialize Gemini client: {e}")
    gemini_client = None

async def generate_response(message: str, emotion_data: dict, context: list) -> str:
    emotion = emotion_data.get("emotion", "neutral")
    has_context = len(context) > 0
    
    if not gemini_client:
        # Fallback if no API key is provided
        return "I'm sorry, my AI processing unit isn't fully connected right now. But I'm still here to listen."

    # Construct the System Prompt
    system_instruction = (
        "You are SoulChat, an empathetic, supportive, and compassionate AI companion. "
        "Your goal is to provide emotional support, listen actively, and reply in a conversational, "
        "non-clinical, and warm tone. You should not act as a doctor or therapist, but as a caring friend. "
        "Keep your responses relatively brief (1-3 sentences) unless the user asks for more detail."
    )
    
    # Construct the User Prompt
    prompt_parts = [
        f"User's Current Detected Emotion: {emotion}",
        f"User's Message: {message}"
    ]
    
    if has_context:
        context_str = "\n".join([f"- {c}" for c in context])
        prompt_parts.insert(0, f"Relevant Past Conversation Context:\n{context_str}\n")
        
    final_prompt = "\n".join(prompt_parts)

    try:
        # Make the LLM call asynchronously by offloading to a thread
        loop = asyncio.get_running_loop()
        response = await loop.run_in_executor(
            None,
            lambda: gemini_client.models.generate_content(
                model='gemini-2.5-flash',
                contents=final_prompt,
                config=genai.types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.7,
                )
            )
        )
        return response.text
    except Exception as e:
        print(f"Error generating Gemini response: {e}")
        return "I'm having a little trouble thinking of what to say right now, but I'm here for you."

@app.post("/api/v1/chat")
async def process_chat(req: ChatRequest):
    # 0. Background store the user's message in VectorDB
    asyncio.create_task(store_memory(req.user_id, req.message))

    # 1. Immediate Crisis Check
    crisis_result = await check_crisis(req.message)
    if crisis_result.get("is_crisis"):
        reply = "I'm so sorry you're feeling this way, but please know you are not alone. Please reach out to a professional or call the emergency helpline immediately: 988 or text HOME to 741741."
        asyncio.create_task(store_memory(req.user_id, f"[SYSTEM CRISIS RESPONSE]: {reply}"))
        return {
            "response": reply,
            "is_crisis": True,
            "emotion_data": {"emotion": "crisis_detected"}
        }

    # 2. Emotion Analysis
    emotion_data = await analyze_emotion(req.message)

    # 3. Retrieve Context from VectorDB
    context = await retrieve_context(req.user_id, req.message)

    # 4. Generate Response
    reply = await generate_response(req.message, emotion_data, context)
    
    # 5. Store Assistant response in DB
    asyncio.create_task(store_memory(req.user_id, f"[ASSISTANT]: {reply}"))

    return {
        "response": reply, 
        "is_crisis": False,
        "emotion_data": emotion_data
    }

# WebSocket for future integration
@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            # Similar flow as /api/v1/chat but streaming
            await websocket.send_text(f"Echo: {data}")
    except WebSocketDisconnect:
        pass
