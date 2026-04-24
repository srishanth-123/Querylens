def chunk_text(transcript: str, chunk_size=300):
    words = transcript.split()
    chunks = []
    current = []

    for w in words:
        current.append(w)
        if len(current) >= chunk_size:
            chunks.append(" ".join(current))
            current = []

    if current:
        chunks.append(" ".join(current))

    return chunks
