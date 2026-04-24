from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import os
import shutil
from dotenv import load_dotenv

# Load env vars explicitly at startup
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    print("WARNING: GEMINI_API_KEY not found in environment variables!")
else:
    print(f"GEMINI_API_KEY loaded: {api_key[:5]}...{api_key[-5:]}")

from app.services.video_ingest import process_video
from app.services.kb_store import add_video_to_kb, clear_kb
from app.services.summarizer import generate_summary
from app.services.qa_engine import rag_answer

app = FastAPI(title="QueryLens RAG Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = "uploaded_videos"
# We still keep transcripts/summaries in memory for simplicity in this demo, 
# but KB is now persistent in ChromaDB.
TRANSCRIPTS = {}
SUMMARIES = {}

def cleanup_state():
    """
    Clears previous state and deletes uploaded files to ensure a fresh start.
    """
    print("Cleaning up previous state...")
    
    # 1. Clear In-Memory Dicts
    TRANSCRIPTS.clear()
    SUMMARIES.clear()
    
    # 2. Clear Knowledge Base
    clear_kb()
    
    # 3. Delete Files in BASE_DIR
    if os.path.exists(BASE_DIR):
        for filename in os.listdir(BASE_DIR):
            file_path = os.path.join(BASE_DIR, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path)
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path)
            except Exception as e:
                print(f"Failed to delete {file_path}. Reason: {e}")
    
    print("Cleanup complete.")

@app.post("/api/videos/upload")
async def upload_video(file: UploadFile = File(...)):
    try:
        # Cleanup before processing new video
        cleanup_state()
        
        os.makedirs(BASE_DIR, exist_ok=True)
        file_path = os.path.join(BASE_DIR, file.filename)

        with open(file_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

        # 1. Transcribe
        print("Starting transcription...")
        transcript = process_video(file_path, BASE_DIR)
        print("Transcription done.")
        
        video_id = f"video_{file.filename}" # Simple ID based on filename
        TRANSCRIPTS[video_id] = transcript

        # 2. Add to Knowledge Base (ChromaDB)
        print("Adding to KB...")
        add_video_to_kb(video_id, transcript)
        print("Added to KB.")

        # 3. Generate Summary
        print("Generating summary...")
        SUMMARIES[video_id] = generate_summary(transcript)
        print("Summary generated.")

        return {
            "video_id": video_id,
            "filename": file.filename,
            "status": "processed",
            "message": "Video uploaded, transcribed, embedded, and summarized successfully.",
        }
    except Exception as e:
        print(f"Error processing video: {e}")
        raise HTTPException(status_code=500, detail=f"Error: {e}")

from app.services.youtube_service import get_youtube_transcript

@app.post("/api/videos/youtube")
async def process_youtube(payload: dict):
    url = payload.get("url")
    if not url:
        raise HTTPException(status_code=400, detail="URL is required")

    try:
        # Cleanup before processing new video
        cleanup_state()
        
        print(f"Processing YouTube URL: {url}")
        
        # 1. Fetch Transcript Directly
        transcript = get_youtube_transcript(url)
        
        # Generate a video ID (we don't have a filename anymore)
        # We can use the YouTube ID or a timestamp
        from app.services.youtube_service import extract_video_id
        yt_id = extract_video_id(url)
        video_id = f"youtube_{yt_id}"
        
        TRANSCRIPTS[video_id] = transcript
        
        # 2. Add to KB
        print("Adding to KB...")
        add_video_to_kb(video_id, transcript)
        
        # 3. Summarize
        print("Generating summary...")
        SUMMARIES[video_id] = generate_summary(transcript)
        
        return {
            "video_id": video_id,
            "filename": f"YouTube Video ({yt_id})",
            "status": "processed",
            "message": "YouTube transcript fetched and processed successfully.",
        }
    except Exception as e:
        print(f"Error processing YouTube video: {e}")
        raise HTTPException(status_code=500, detail=f"Error: {e}")

@app.get("/api/videos/{video_id}/summary")
def get_summary(video_id: str):
    # SUMMARIES[video_id] is now a dict {"summary": ..., "questions": ...}
    data = SUMMARIES.get(video_id)
    if not data:
        return {"video_id": video_id, "summary": "Summary not found.", "questions": []}
    
    # If for some reason it's still a string (old data), wrap it
    if isinstance(data, str):
        return {"video_id": video_id, "summary": data, "questions": []}
        
    return {
        "video_id": video_id, 
        "summary": data.get("summary", ""), 
        "questions": data.get("questions", [])
    }

@app.get("/api/videos/{video_id}/transcript")
def get_transcript(video_id: str):
    return {"video_id": video_id, "transcript": TRANSCRIPTS.get(video_id, "Transcript not found.")}

@app.post("/api/videos/{video_id}/qa")
async def ask(video_id: str, payload: dict):
    question = payload.get("question")
    if not question:
        raise HTTPException(status_code=400, detail="Question is required")

    answer, context = rag_answer(video_id, question)
    
    return {
        "video_id": video_id,
        "question": question,
        "answer": answer,
        "context_snippets": context,
    }
