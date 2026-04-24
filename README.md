# QueryLens - Video RAG Platform

A Retrieval-Augmented Generation (RAG) platform for video content, powered by **Google Gemini**.

## Why QueryLens? (RAG vs Normal AI)

**Normal AI (e.g., ChatGPT, Gemini Web UI)**:
- Relies on pre-trained general knowledge.
- Doesn't know about your specific private videos or files.
- Can "hallucinate" if asked about specific details it hasn't seen.

**QueryLens (This Project)**:
- **Grounded**: It "watches" your video (reads the transcript) before answering.
- **Specific**: It answers *only* based on the content of that video.
- **Automated**: It handles the entire pipeline: 
    1.  **Ingestion**: Downloads audio from YouTube or uploads files.
    2.  **Transcription**: Uses Gemini to convert speech to text (multilingual support!).
    3.  **Retrieval**: Finds the exact part of the video relevant to your question.
    4.  **Answer**: Generates an accurate answer based on that specific context.

## Prerequisites

- **Python 3.8+**
- **Node.js 18+** (Note: Ensure your Node version is compatible with your system. If `npm install` fails, try using `nvm` to switch to a stable LTS version like v18 or v20).
- **Gemini API Key**: Get one from [Google AI Studio](https://aistudio.google.com/).

## Setup & Run

### 1. Backend

The backend is a FastAPI application that handles video processing, embedding, and Q&A.

1.  Navigate to the backend directory:
    ```bash
    cd backend
    ```

2.  Create and activate a virtual environment (if not already done):
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```

3.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

4.  Configure Environment Variables:
    - Open `.env` file.
    - Add your Gemini API Key:
      ```env
      GEMINI_API_KEY=your_actual_api_key_here
      ```

5.  Run the server:
    ```bash
    uvicorn app.main:app --reload --port 8000
    ```
    (The server will start at `http://127.0.0.1:8000`)

### 2. Frontend

The frontend is a React application built with Vite.

1.  Navigate to the frontend directory:
    ```bash
    cd frontend
    ```

2.  Install dependencies:
    ```bash
    npm install
    ```

3.  Run the development server:
    ```bash
    npm run dev
    ```
    (The app will usually start at `http://localhost:5173`)

## Usage

1.  Open the Frontend URL in your browser.
2.  **Upload a Video**: Select a video/audio file and click "Upload".
3.  **Wait for Processing**: The system will transcribe, embed, and summarize the video.
4.  **View Summary**: Read the generated summary.
5.  **Ask Questions**: Type a question about the video content and get an answer based on the transcript.

## Troubleshooting

- **"Mock" Responses**: If you see "This is a mock..." responses, it means your `GEMINI_API_KEY` is missing, invalid, or quota exceeded. Check your `.env` file.
- **Frontend Crash (dyld: Symbol not found)**:
    - Your system's default Node.js version is incompatible with your macOS version.
    - **Fix**: Run the following command to use the compatible version installed on your system:
      ```bash
      export PATH="/usr/local/bin:$PATH" && npm run dev
      ```
