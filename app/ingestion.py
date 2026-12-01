def chunk_text(file_path: str, text: str, chunk_size: int = 50) -> list[dict]:
    lines = text.splitlines()
    chunks = []

    for i in range(0, len(lines), chunk_size):
        chunk = lines[i:i + chunk_size]
        start_line = i + 1 
        end_line = i + len(chunk)
        content = "\n".join(chunk)

        chunks.append({"file_path": file_path, "start_line": start_line, "end_line": end_line, "content": content})
    return chunks 
        
        

