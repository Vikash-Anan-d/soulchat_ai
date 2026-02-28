from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
import asyncio
from transformers import pipeline
try:
    from memory import memory_db
except ImportError:
    memory_db = None

app = FastAPI(title="SoulChat AI Service")

# Initialize the zero-shot classification pipeline for emotions
print("Loading emotion classification model...")
emotion_classifier = pipeline(
    "text-classification", 
    model="SamLowe/roberta-base-go_emotions", 
    top_k=3
)
print("Model loaded successfully.")

class AIRequest(BaseModel):
    text: str

class MemoryRequest(BaseModel):
    user_id: str
    text: str
    
class RetrieveRequest(BaseModel):
    user_id: str
    query: str

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "ai-service"}

@app.post("/analyze/emotion")
async def analyze_emotion(req: AIRequest):
    try:
        # Run inference (in a real blocking scenario, use run_in_executor)
        results = emotion_classifier(req.text)
        
        # Results is a list of lists of dicts [{'label': 'joy', 'score': 0.9}]
        top_emotion = results[0][0]
        
        return {
            "emotion": top_emotion["label"],
            "confidence": top_emotion["score"],
            "all_scores": results[0]
        }
    except Exception as e:
        print(f"Error in emotion analysis: {e}")
        # Fallback
        return {"emotion": "neutral", "confidence": 1.0, "all_scores": []}

@app.post("/detect/crisis")
async def detect_crisis(req: AIRequest):
    text_lower = req.text.lower()
    crisis_keywords = [
        "suicide", "kill myself", "want to die", "end it all", 
        "self harm", "cut myself", "no reason to live"
    ]
    
    is_crisis = any(keyword in text_lower for keyword in crisis_keywords)
    
    return {
        "is_crisis": is_crisis,
        "matched_keywords": [k for k in crisis_keywords if k in text_lower] if is_crisis else []
    }

@app.post("/memory/store")
async def store_memory(req: MemoryRequest, background_tasks: BackgroundTasks):
    if memory_db is None:
        return {"status": "error", "message": "Memory module not loaded"}
        
    # Store memory asynchronously
    background_tasks.add_task(memory_db.add_memory, f"{req.user_id}: {req.text}")
    return {"status": "success", "message": "Memory storing in background"}

@app.post("/memory/retrieve")
async def retrieve_memory(req: RetrieveRequest):
    if memory_db is None:
        return {"context": []}
        
    results = memory_db.retrieve_context(req.query)
    return {"context": results}
