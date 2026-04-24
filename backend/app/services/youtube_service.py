import re
import os
import yt_dlp
from youtube_transcript_api import YouTubeTranscriptApi
from app.services.video_ingest import process_video

BASE_DIR = "uploaded_videos"

def extract_video_id(url: str) -> str:
    """
    Extracts the video ID from a YouTube URL.
    """
    # Shortened URL
    match = re.search(r"youtu\.be\/([a-zA-Z0-9_-]+)", url)
    if match:
        return match.group(1)
    
    # Standard URL
    match = re.search(r"v=([a-zA-Z0-9_-]+)", url)
    if match:
        return match.group(1)
        
    # Embed URL
    match = re.search(r"embed\/([a-zA-Z0-9_-]+)", url)
    if match:
        return match.group(1)

    raise ValueError("Invalid YouTube URL")

def download_audio(url: str) -> str:
    """
    Downloads audio from YouTube URL using yt-dlp.
    Returns the absolute path to the downloaded file.
    """
    os.makedirs(BASE_DIR, exist_ok=True)
    
    # Fallback options if ffmpeg is missing (just download m4a/webm)
    # Since we know user might not have ffmpeg, let's try to get m4a directly which Gemini supports
    # Fallback options if ffmpeg is missing (just download m4a/webm)
    # Since we know user might not have ffmpeg, let's try to get m4a directly which Gemini supports
    ydl_opts_simple = {
        'format': 'bestaudio[ext=m4a]/bestaudio',
        'outtmpl': os.path.join(BASE_DIR, '%(id)s.%(ext)s'),
        'quiet': True,
        'noplaylist': True, # CRITICAL: Ensure we don't download the whole mix
    }

    # Construct a clean URL with just the video ID to be safe
    try:
        video_id = extract_video_id(url)
        clean_url = f"https://www.youtube.com/watch?v={video_id}"
    except:
        clean_url = url # Fallback to original if extraction fails (unlikely)

    try:
        with yt_dlp.YoutubeDL(ydl_opts_simple) as ydl:
            info = ydl.extract_info(clean_url, download=True)
            filename = ydl.prepare_filename(info)
            return os.path.abspath(filename)
    except Exception as e:
        print(f"yt-dlp error: {e}")
        raise e

def get_video_metadata(url: str) -> dict:
    """
    Fetches video metadata using yt-dlp.
    """
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'skip_download': True,
        'noplaylist': True
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return {
                "title": info.get("title", "Unknown Title"),
                "uploader": info.get("uploader", "Unknown Channel"),
                "description": info.get("description", ""),
                "upload_date": info.get("upload_date", "")
            }
    except Exception as e:
        print(f"Metadata fetch failed: {e}")
        return {}

def get_youtube_transcript(url: str) -> str:
    """
    Fetches the transcript of a YouTube video.
    If no transcript is found, falls back to downloading audio and transcribing with Gemini.
    Returns the transcript PREPENDED with video metadata.
    """
    video_id = extract_video_id(url)
    
    # 1. Fetch Metadata
    metadata = get_video_metadata(url)
    metadata_text = (
        f"Video Metadata:\n"
        f"Title: {metadata.get('title')}\n"
        f"Channel: {metadata.get('uploader')}\n"
        f"Description: {metadata.get('description')}\n\n"
        f"Transcript:\n"
    )
    
    transcript_text = ""
    
    try:
        print(f"Fetching transcript for video ID: {video_id}")
        
        # Instantiate the API
        yt = YouTubeTranscriptApi()
        
        # list_transcripts gives us more control
        transcript_list = yt.list(video_id)
        
        transcript = None
        
        # 1. Try to find English transcripts (manual or generated)
        try:
            transcript = transcript_list.find_transcript(['en', 'en-US', 'en-GB'])
        except:
            # 2. If English not found, try to get *any* transcript
            print("English transcript not found. Looking for other languages...")
            for t in transcript_list:
                transcript = t
                break
        
        if not transcript:
             raise Exception("No transcript found for this video.")

        print(f"Using transcript in language: {transcript.language_code}")
        
        # Fetch the actual data
        transcript_data = transcript.fetch()
        
        # Combine text parts
        transcript_text = " ".join([snippet.text for snippet in transcript_data])

    except Exception as e:
        print(f"Transcript fetch failed: {e}")
        print("Falling back to audio download and Gemini transcription...")
        
        try:
            # Fallback: Download and Transcribe
            audio_path = download_audio(url)
            print(f"Audio downloaded to: {audio_path}")
            
            transcript_text = process_video(audio_path, BASE_DIR)
            
            # Cleanup (optional, but good practice)
            # os.remove(audio_path) 
            
        except Exception as inner_e:
            print(f"Fallback failed: {inner_e}")
            raise inner_e

    # Combine Metadata + Transcript
    full_text = metadata_text + transcript_text
    return full_text
