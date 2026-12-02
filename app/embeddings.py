from openai import OpenAI

class OpenAIEmbedder:
    def __init__(self, api_key, embedding_model):
        self.client = OpenAI(api_key=api_key)
        self.embedding_model = embedding_model

    def embed(self, texts: list[str]) -> list[list[float]]:
        client = self.client
        response = self.client.embeddings.create(model=self.embedding_model, input=texts)
        for item in response.data:
            return [item.embedding for item in response.data]

    