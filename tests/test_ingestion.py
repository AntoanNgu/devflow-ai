from app.ingestion import chunk_text

def test_correct_chunker_cuts():
    text = "\n".join([str(n) for n in range(1, 121)])
    chunks = chunk_text("main.py", text)
    assert len(chunks) == 3
    assert chunks[0]["start_line"] == 1 
    assert chunks[0]["end_line"] == 50
    assert chunks[1]["start_line"] == 51
    assert chunks[1]["end_line"] == 100
    assert chunks[2]["start_line"] == 101
    assert chunks[2]["end_line"] == 120

def test_empty_string():
    assert chunk_text("main.py", "") == []

def test_seven_line_file_gives_one_chunk():
    text = "\n".join([str(n) for n in range(1, 8)])
    chunks = chunk_text("main.py", text)
    assert len(chunks) == 1
    assert chunks[0]["start_line"] == 1
    assert chunks[0]["end_line"] == 7
    
