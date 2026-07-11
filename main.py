from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import FileResponse
from services import (
    QuizGenerationRequest,
    validate_url,
    extract_metadata,
    process_subtitles,
    run_quiz_generation
)

app = FastAPI(
    title="YouTube Subtitle Extractor & Quiz Generator API",
    description="Minimal FastAPI modular gateway serving subtitle listings, text transcript downloads, and custom Groq quiz generation.",
    version="1.1.0"
)

@app.get("/")
def serve_dashboard():
    """Serve the static HTML dashboard from the local filesystem."""
    return FileResponse("static/index.html")

@app.get("/list")
def get_subtitles_list_get(url: str = Query(..., description="YouTube video URL")):
    """List available English subtitle tracks for a YouTube URL."""
    validate_url(url)
    info = extract_metadata(url)
    return process_subtitles(info)

@app.post("/quiz/generate")
def generate_quiz_endpoint(request: QuizGenerationRequest):
    """Generate a custom multiple choice quiz based on the video transcript using Groq."""
    return run_quiz_generation(request)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)

