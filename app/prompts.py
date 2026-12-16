from app.models import Chunk 

INSTRUCTIONS = """Answer only using chunks that are provided.
Cite the label of each chunk that you used to answer, in [file:start-end] form.
If an answer cannot be built from the chunks reply with "Not enough information provided to answer". """


def build_prompt(question: str, chunks: list[Chunk]) -> str:
    parts = [INSTRUCTIONS]

    for chunk in chunks:
        part = f"[{chunk.file_path}:{chunk.start_line}-{chunk.end_line}]\n{chunk.content}"
        parts.append(part)
    question_part = f"Question: {question}"
    parts.append(question_part)

    return "\n\n".join(parts)