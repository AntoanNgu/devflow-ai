from openai import OpenAI

class OpenAIChatClient:
    def __init__(self, api_key, chat_model):
        self.client = OpenAI(api_key=api_key)
        self.chat_model = chat_model

    def chat(self, prompt: str) -> str:
        completion = self.client.chat.completions.create(model=self.chat_model,messages=[{"role": "user", "content": prompt}])
        return completion.choices[0].message.content
