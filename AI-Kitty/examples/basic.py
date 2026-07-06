import os
from ai_kitty import AI

AI.add(
    name="Groq",
    model="qwen/qwen3-235b-a22b",
    api=os.getenv("GROQ_API_KEY"),#if u have ur key in .env
    baseurl="https://api.groq.com/openai/v1",
    multimodal=True,
)

AI.launch()