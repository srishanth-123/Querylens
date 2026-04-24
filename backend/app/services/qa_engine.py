import os
from typing import Tuple, List
import google.generativeai as genai
from dotenv import load_dotenv
from app.services.kb_store import query_kb

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

def rag_answer(video_id: str, question: str) -> Tuple[str, List[str]]:
    """
    Retrieve context from KB and answer the question using Gemini.
    """
    # 1. Retrieve relevant chunks
    # 1. Retrieve relevant chunks
    context_chunks = query_kb(video_id, question)
    
    context_str = ""
    if context_chunks:
        context_str = "\n\n".join(context_chunks)

    # 2. Generate answer
    try:
        model = genai.GenerativeModel("gemini-flash-latest")
        
        answer = "NO_ANSWER_FOUND"

        # Step 1: Strict RAG (Only if we have context)
        if context_str:
            response = model.generate_content(
                f"Answer the user's question based ONLY on the provided context. If the answer is not in the context, output ONLY the string: NO_ANSWER_FOUND\n"
                f"IMPORTANT: Provide the answer IN ENGLISH, even if the context or question is in another language.\n\n"
                f"Context:\n{context_str}\n\nQuestion: {question}"
            )
            answer = response.text.strip()
        
        # Step 2: Fallback to General Knowledge
        if "NO_ANSWER_FOUND" in answer:
            print("RAG failed (or no context). Falling back to general knowledge...")
            fallback_response = model.generate_content(
                f"The user asked: '{question}'.\n"
                f"This information was not found in the specific video context provided earlier.\n"
                f"Please answer this question using your general knowledge.\n"
                f"Start your response with: 'The video doesn't mention this, but...'\n"
                f"Answer IN ENGLISH."
            )
            return fallback_response.text.strip(), context_chunks
            
        return answer, context_chunks

    except Exception as e:
        print(f"Error generating answer: {e}")
        return "This is a mock answer because the Gemini API key is missing or invalid.", []
