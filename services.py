import os
import sys
import json
import tempfile
import subprocess
import re
from pathlib import Path
from urllib.parse import urlparse
from fastapi import HTTPException
from pydantic import BaseModel

# ==================== Pydantic Schemas ====================

class URLRequest(BaseModel):
    url: str

class QuizQuestion(BaseModel):
    question: str
    options: list[str]
    correct_option: str

class Quiz(BaseModel):
    title: str
    questions: list[QuizQuestion]

class QuizGenerationRequest(BaseModel):
    url: str
    lang_code: str
    is_auto: bool
    num_questions: int

# ==================== Helper Functions ====================

def validate_url(url: str):
    """Validate YouTube URL structure."""
    try:
        res = urlparse(url)
        if not all([res.scheme, res.netloc]):
            raise ValueError
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid YouTube URL format.")

def extract_metadata(url: str):
    """Run yt-dlp to extract JSON metadata."""
    try:
        # Run yt-dlp --dump-json to get full structured metadata
        process = subprocess.run(
            ["yt-dlp", "--dump-json", "--skip-download", url],
            capture_output=True,
            text=True,
            check=True
        )
        video_info = json.loads(process.stdout)
        return video_info
    except subprocess.CalledProcessError as e:
        err = e.stderr.strip() if e.stderr else "Unknown error running yt-dlp"
        raise HTTPException(status_code=400, detail=f"Failed to fetch video metadata: {err}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error fetching metadata: {str(e)}")

def process_subtitles(video_info: dict) -> dict:
    """Filter and structure subtitles, keeping only English ones."""
    title = video_info.get("title", "Unknown Title")
    uploader = video_info.get("uploader", "Unknown Uploader")
    duration = video_info.get("duration", 0)
    thumbnail = video_info.get("thumbnail", "")
    view_count = video_info.get("view_count", 0)

    # 1. Parse Standard Subtitles
    subtitles_dict = video_info.get("subtitles", {})
    subtitles_list = []
    for lang_code, formats in subtitles_dict.items():
        if not formats:
            continue
        # Filter for English only (base language code is 'en')
        if lang_code.lower().split('-')[0] != 'en':
            continue
        lang_name = formats[0].get("name", "Unknown")
        formats_list = sorted(list(set(f.get("ext", "") for f in formats if f.get("ext"))))
        subtitles_list.append({
            "lang_code": lang_code,
            "lang_name": lang_name,
            "is_auto": False,
            "formats": formats_list
        })

    # 2. Parse Automatic Captions
    auto_captions_dict = video_info.get("automatic_captions", {})
    auto_list = []
    for lang_code, formats in auto_captions_dict.items():
        if not formats:
            continue
        # Filter for English only
        if lang_code.lower().split('-')[0] != 'en':
            continue
        lang_name = formats[0].get("name", "Unknown")
        formats_list = sorted(list(set(f.get("ext", "") for f in formats if f.get("ext"))))
        auto_list.append({
            "lang_code": lang_code,
            "lang_name": lang_name,
            "is_auto": True,
            "formats": formats_list
        })

    return {
        "title": title,
        "uploader": uploader,
        "duration": duration,
        "thumbnail": thumbnail,
        "view_count": view_count,
        "subtitles": sorted(subtitles_list, key=lambda x: x["lang_name"]),
        "automatic_captions": sorted(auto_list, key=lambda x: x["lang_name"])
    }

def clean_srt(srt_content: str) -> str:
    """Strip subtitle numbers, timestamps, HTML tags, and duplicate consecutive lines."""
    lines = srt_content.splitlines()
    cleaned_lines = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        # Skip subtitle block indices
        if line.isdigit():
            continue
        # Skip timestamp timelines
        if "-->" in line:
            continue
        # Strip XML/HTML style tags like <c> or <i>
        line = re.sub(r'<[^>]*>', '', line)
        line = line.strip()
        if not line:
            continue
        # Deduplicate identical consecutive lines
        if cleaned_lines and cleaned_lines[-1] == line:
            continue
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines)

def download_and_extract_transcript(url: str, lang_code: str, is_auto: bool) -> str:
    """Download subtitle track and return the cleaned transcript text."""
    validate_url(url)
    
    with tempfile.TemporaryDirectory() as temp_dir:
        output_prefix = os.path.join(temp_dir, "sub")
        
        args = [
            "yt-dlp",
            "--skip-download",
            "--sub-langs", lang_code,
            "--convert-subs", "srt",
            "--output", output_prefix,
        ]
        
        if is_auto:
            args.extend(["--write-auto-subs", "--no-write-subs"])
        else:
            args.extend(["--write-subs", "--no-write-auto-subs"])
            
        args.append(url)
        
        try:
            subprocess.run(args, capture_output=True, text=True, check=True)
        except subprocess.CalledProcessError as e:
            err = e.stderr.strip() if e.stderr else "Unknown error downloading subtitle"
            raise HTTPException(
                status_code=400,
                detail=f"Failed to retrieve subtitle transcript: {err}"
            )
            
        expected_file = Path(f"{output_prefix}.{lang_code}.srt")
        
        if not expected_file.exists():
            srt_files = list(Path(temp_dir).glob("*.srt"))
            if srt_files:
                expected_file = srt_files[0]
            else:
                raise HTTPException(
                    status_code=404,
                    detail="Subtitle file was not found for transcript extraction."
                )
                
        try:
            raw_srt = expected_file.read_text(encoding="utf-8")
            return clean_srt(raw_srt)
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to read downloaded subtitle file: {str(e)}"
            )

def run_quiz_generation(request: QuizGenerationRequest) -> dict:
    """Generate structured quiz via Groq and llama-3.3-70b-versatile."""
    transcript_text = download_and_extract_transcript(request.url, request.lang_code, request.is_auto)

    if not transcript_text.strip():
        raise HTTPException(
            status_code=400,
            detail="The subtitle transcript is empty. Cannot generate a quiz."
        )

    # Check for Groq API Key
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=400,
            detail="GROQ_API_KEY environment variable is not set. Please configure it to enable quiz generation."
        )

    try:
        from groq import Groq
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="The 'groq' package is not installed."
        )

    try:
        client = Groq(api_key=api_key)
        
        # Limit transcript text size to prevent token limit issues
        truncated_transcript = transcript_text[:12000]
        
        prompt = f"""
        Generate a multiple choice quiz based on the following video transcript.
        The quiz must contain exactly {request.num_questions} questions.
        Each question must have exactly 4 options, and you must specify the exact correct option.
        Ensure that the correct_option is exactly equal to one of the 4 strings in the options list.
        
        Transcript:
        {truncated_transcript}
        """

        response = client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert quiz generation assistant. Based on the provided video transcript, generate a multiple choice quiz. Output ONLY valid JSON matching the requested schema structure.",
                },
                {"role": "user", "content": prompt},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "quiz_generation",
                    "schema": Quiz.model_json_schema()
                }
            }
        )
        
        response_content = response.choices[0].message.content
        quiz_data = Quiz.model_validate(json.loads(response_content))
        return quiz_data.model_dump()
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating quiz from Groq: {str(e)}"
        )
