from app.ingestion import chunk_text, list_files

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

def test_list_files(tmp_path):
    (tmp_path / "main.py").write_text("print('hi')")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guide.md").write_text("# Guide")
    (tmp_path / ".venv" / "lib").mkdir(parents=True)
    (tmp_path / ".venv" / "lib" / "helper.py").write_text("hello")
    (tmp_path / "big.py").write_text("x" * (200 * 1024))
    (tmp_path / "logo.png").write_text("not really an image")
    (tmp_path/ ".env").write_text("SECRET=abc")
    results = list_files(str(tmp_path))
    assert sorted(results) == ["docs/guide.md", "main.py"]


    

                                      
    
