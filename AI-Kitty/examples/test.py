  
from ai_kitty import AI

AI.add(
    name="Groq",
    model="qwen/qwen3.6-27b",
    api="...",
    baseurl="https://api.groq.com/openai/v1",
    multimodal=True,            
)

    

AI.voice(False)          # Voice OFF   U CAN CHANGE IT
AI.multimodal(True)      # Enable image upload

AI.launch()