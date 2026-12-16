from app.prompts import INSTRUCTIONS, build_prompt
from app.models import Chunk

def test_correct_string_format():
    question = "What does main.py code do"
    chunk_one = Chunk(file_path="src/dotenv/main.py", start_line=51, end_line=100, content="def load_dotenv(): ...")
    chunk_two = Chunk(file_path="src/dotenv/main.py", start_line=101, end_line=150, content="set_as_environment_variables(self) -> bool: ...")

    prompt = build_prompt(question=question, chunks=[chunk_one, chunk_two])
    assert "[src/dotenv/main.py:51-100]\ndef load_dotenv(): ..." in prompt
    assert "[src/dotenv/main.py:101-150]\nset_as_environment_variables(self) -> bool: ..." in prompt
    assert f"Question: {question}" in prompt
    assert prompt.index(INSTRUCTIONS) < prompt.index("[src/dotenv/main.py:51-100]") < prompt.index("[src/dotenv/main.py:101-150]") < prompt.index(f"Question: {question}")