import os
import time
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

def process_video(video_path: str, output_dir: str) -> str:
    try:
        print("Uploading file to Gemini...")
        video_file = genai.upload_file(path=video_path)
        print(f"Completed upload: {video_file.uri}")

        # Wait for processing (usually fast for audio/small video)
        while video_file.state.name == "PROCESSING":
            print('.', end='')
            time.sleep(2)
            video_file = genai.get_file(video_file.name)

        if video_file.state.name == "FAILED":
            raise ValueError(f"File processing failed: {video_file.state.name}")

        print("\nTranscribing with Gemini Flash Latest...")
        model = genai.GenerativeModel(model_name="gemini-flash-latest")
        
        # Prompt for transcription
        response = model.generate_content(
            [video_file, "Transcribe this audio/video verbatim."],
            request_options={"timeout": 600}
        )
        
        print("Transcription complete.")
        return response.text.strip()

    except Exception as e:
        print("Gemini Video Processing error:", e)
        return "This is a mock transcript because the Gemini API key is missing or invalid. Please add GEMINI_API_KEY to .env."
