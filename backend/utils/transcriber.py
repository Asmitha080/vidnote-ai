# utils/transcriber.py
from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound
import re

def extract_video_id(url: str) -> str:
    """
    Extract YouTube video ID from a URL.
    """
    pattern = r"(?:v=|youtu\.be/)([A-Za-z0-9_-]{11})"
    match = re.search(pattern, url)
    if not match:
        raise ValueError("Invalid YouTube URL")
    return match.group(1)

def transcribe_audio(url: str) -> str:
    """
    Fetch the transcript of a YouTube video using youtube-transcript-api v1.2.2.
    Returns full transcript as a single string.
    Raises RuntimeError if transcript is unavailable.
    """
    video_id = extract_video_id(url)

    try:
        # Create an instance of YouTubeTranscriptApi
        api = YouTubeTranscriptApi()

        # Get the list of available transcripts
        transcript_list = api.list(video_id)

        # Prefer manually created English transcript, fallback to auto-generated
        try:
            transcript = transcript_list.find_manually_created_transcript(['en'])
        except NoTranscriptFound:
            transcript = transcript_list.find_generated_transcript(['en'])

        # Fetch transcript data
        transcript_data = transcript.fetch()

        # Combine transcript texts into a single string
        transcript_text = " ".join([t.text for t in transcript_data])

        if not transcript_text.strip():
            raise RuntimeError("Transcript is empty")
        return transcript_text

    except TranscriptsDisabled:
        raise RuntimeError("Transcript is disabled for this video")
    except NoTranscriptFound:
        raise RuntimeError("No transcript found for this video")
    except Exception as e:
        raise RuntimeError(f"Failed to fetch transcript: {e}")
