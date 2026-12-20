
class FakeEmbedder:
    def embed(self, texts: list[str]) -> list[list[float]]:
        return [[0.1] * 1536 for _ in texts]

class FakeLLM:
    def __init__(self, answer: str | None = "[src/dotenv/main.py:351-400]"):
        self.answer = answer
        self.prompts = []

    def chat(self, prompt: str) -> str | None:
        self.prompts.append(prompt)
        return self.answer
    
        