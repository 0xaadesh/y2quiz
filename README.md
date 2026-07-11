# YouTube Subtitle Extractor & Quiz Generator

[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Groq](https://img.shields.io/badge/Groq-f3a01d?style=for-the-badge&logo=openai&logoColor=white)](https://groq.com/)
[![yt-dlp](https://img.shields.io/badge/yt--dlp-FF0000?style=for-the-badge&logo=youtube&logoColor=white)](https://github.com/yt-dlp/yt-dlp)

A lightweight FastAPI application and web dashboard that extracts English subtitles (both manual and auto-generated) from YouTube videos using `yt-dlp`, and automatically generates custom multiple-choice comprehension quizzes using the Groq API (powered by Llama 4 Scout).

---

## Features
- **Subtitle Extraction**: Extracts available manual or auto-generated English subtitle tracks directly from any YouTube video.
- **Transcript Cleaning**: Post-processes subtitle files (SRT) to strip out line indices, timestamps, styling markup, and duplicate consecutive lines for clean reading.
- **AI Quiz Generation**: Integrates with Groq and Llama 4 Scout to build custom, multiple-choice quizzes with a user-specified number of questions.
- **Interactive UI & Exports**: A single-page Brutalist-style web dashboard to list subtitles, download transcripts, generate quizzes, view questions, check answers, and export quizzes. Supports downloading in standard **JSON** format and Moodle-compatible **GIFT** text format.

## Demonstration Video
<video src="https://github.com/user-attachments/assets/a09ea855-a386-483c-8d6e-0c13184affa9" controls width="100%"></video>

## Sequence Diagram
```mermaid
sequenceDiagram
    actor User
    participant UI as Web Dashboard (HTML/CSS/JS)
    participant API as FastAPI Backend (main.py)
    participant YTDLP as yt-dlp CLI
    participant Groq as Groq Cloud API

    User->>UI: Enter YouTube URL & Click Extract
    UI->>API: GET /list?url=<url>
    API->>YTDLP: Run yt-dlp --dump-json
    YTDLP-->>API: Return video metadata & subtitle list
    API-->>UI: Return metadata (title, author, subtitle tracks)
    UI-->>User: Render video details & quiz config panel

    User->>UI: Select subtitle track, question count, and click Generate Quiz
    UI->>API: POST /quiz/generate (url, lang_code, is_auto, num_questions)
    API->>YTDLP: Download specific subtitle track (.srt)
    YTDLP-->>API: Subtitle file saved
    API->>API: Clean SRT (strip timestamps, tags, duplicate lines)
    API->>Groq: Request quiz generation with transcript using Llama-4-Scout
    Groq-->>API: Return validated JSON quiz structure
    API-->>UI: Return quiz payload (JSON)
    UI-->>User: Render interactive quiz options
    User->>UI: Click "Download JSON" or "Download GIFT"
    UI->>UI: Formulate download (or convert to GIFT format text for Moodle)
    UI-->>User: Download file to local disk
```

## File Structure
```text
.
├── static/
│   └── index.html
├── .env
├── .env.example
├── .gitignore
├── .python-version
├── main.py
├── pyproject.toml
├── services.py
├── uv.lock
└── README.md
```

## Important Files
- [main.py](main.py) — Gateway FastAPI application serving the dashboard static page and hosting API routes for listing subtitles and generating quizzes.
- [services.py](services.py) — Contains core business logic, helpers, cleaning utilities for SRT subtitles, and the prompt engineering code for Groq quiz generation.
- [static/index.html](static/index.html) — Interactive, Brutalist-style single-page frontend application for the dashboard.
- [pyproject.toml](pyproject.toml) — Manages Python dependencies (FastAPI, Groq, dotenv, Uvicorn).

## Installation

1. Clone the repository.
2. Create a `.env` file from `.env.example` and configure your `GROQ_API_KEY`.
3. Install dependencies:
   ```bash
   uv sync
   ```

## Usage

Start the FastAPI application:
```bash
uv run main.py
```

### Accessing the Dashboard
Open your web browser and navigate to:
```text
http://127.0.0.1:8000/
```

### API Endpoints
- **GET** `/` - Serves the web-based user dashboard.
- **GET** `/list?url=<youtube_url>` - Extracts metadata and returns available English subtitle tracks.
- **POST** `/quiz/generate` - Downloads subtitles, processes them, and returns a generated quiz.
  - **Payload Structure**:
    ```json
    {
      "url": "string",
      "lang_code": "string",
      "is_auto": boolean,
      "num_questions": integer
    }
    ```

## Configuration
- Project dependencies and metadata are configured in [pyproject.toml](pyproject.toml).
- Local environment settings (such as the API key) are managed in the `.env` file.

## Environment Variables
| Variable | Description |
|----------|-------------|
| `GROQ_API_KEY` | API Key used to authenticate requests to the Groq Cloud API for quiz generation. |

## Tech Stack
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla), Bricolage Grotesque Google Font.
- **Backend**: Python, FastAPI, Uvicorn, Pydantic.
- **APIs & LLMs**: Groq Cloud API (`meta-llama/llama-4-scout-17b-16e-instruct`).
- **Dependencies**: `yt-dlp` command-line tool.
