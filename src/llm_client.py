import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

class LLMClient:
    def __init__(self, api_key_env="GROQ_API_KEY",
                 base_url="https://api.groq.com/openai/v1",
                 model="openai/gpt-oss-120b"):
        self.client = OpenAI(api_key=os.environ[api_key_env], base_url=base_url)
        self.model = model

    def generate(self, system: str, user: str) -> str:
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": user}],
            temperature=0,
        )
        return resp.choices[0].message.content
