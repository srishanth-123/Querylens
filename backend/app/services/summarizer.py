import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

import json

def generate_summary(text: str) -> dict:
    """
    Generate a concise summary and suggested questions using Gemini.
    Returns a dict: {"summary": str, "questions": List[str]}
    """
    if not text:
        return {"summary": "No transcript available.", "questions": []}

    try:
        model = genai.GenerativeModel("gemini-flash-latest")
        prompt = (
            "You are an AI assistant. Analyze the following video transcript and provide:\n"
            "1. A concise summary of the content IN ENGLISH.\n"
            "2. Three interesting questions IN ENGLISH that a user might ask about this video.\n\n"
            "Output your response strictly as a JSON object with keys 'summary' (string) and 'questions' (list of strings).\n"
            "Ensure all text in the JSON is in English, even if the transcript is in another language.\n"
            f"Transcript:\n{text[:30000]}"
        )
        
        response = model.generate_content(prompt)
        
        # Clean up code blocks if present
        raw_text = response.text.strip()
        if raw_text.startswith("```json"):
            raw_text = raw_text[7:]
        if raw_text.startswith("```"):
            raw_text = raw_text[3:]
        if raw_text.endswith("```"):
            raw_text = raw_text[:-3]
            
        data = json.loads(raw_text.strip())
        return data
        
    except Exception as e:
        print(f"Error generating summary: {e}")
        return {
            "summary": "Error generating summary.", 
            "questions": []
        }
