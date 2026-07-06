# Replace with your ai.py
from __future__ import annotations

import os
import json
import base64

try:
    from google import genai
except ImportError:
    genai = None

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


class _Model:
    def __init__(
        self,
        name,
        model,
        api="",
        baseurl="",
        multimodal=False,
        voice=True,
    ):
        self.name = name
        self.model = model
        self.api = api
        self.baseurl = baseurl.rstrip("/")
        self.multimodal = multimodal
        self.voice = voice

class AI:

    models = {}
    history: list[dict] = []
    current = None

    system = "You are a helpful AI."
    title = "AI Kitty"

    ui_style = "chatgpt"
    theme_name = "dark"

    memory_file = None

    use_voice = False
    use_images = False

    @classmethod
    def add(
        cls,
        name,
        model,
        api="",
        baseurl="",
        multimodal=False,

    ):
        cls.models[name] = _Model(
            name,
            model,
            api,
            baseurl,
            multimodal,
            
        )

        if cls.current is None:
            cls.current = name

    @classmethod
    def system_prompt(cls, text):
        cls.system = text

    @classmethod
    def name(cls, text):
        cls.title = text

    @classmethod
    def voice(cls, enable=True):
        cls.use_voice = enable

    @classmethod
    def multimodal(cls, enable=True):
        cls.use_images = enable


    @classmethod
    def memory(cls, file="history.json"):
        cls.memory_file = file

    @staticmethod
    def _img(path):
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()

    @classmethod
    def ask(cls, prompt, files=None, model=None):

        if model not in cls.models:
            raise ValueError(f"Unknown model: {model}")

        m = cls.models[model]

        # ---------------- GOOGLE ----------------

        if "generativelanguage.googleapis.com" in m.baseurl.lower():

            if genai is None:
                raise ImportError("Install: pip install google-genai")

            client = genai.Client(api_key=m.api)

            parts = [cls.system]

            for h in cls.history:
                parts.append(f"{h['role']}: {h['content']}")

            parts.append(prompt)

            if files and m.multimodal:
                from PIL import Image

                for f in files:
                    parts.append(Image.open(f))

            reply = client.models.generate_content(
                model=m.model,
                contents=parts,
            ).text or ""

        # ---------------- OPENAI COMPATIBLE ----------------

        else:

            if OpenAI is None:
                raise ImportError("Install: pip install openai")

            client = OpenAI(
                api_key=m.api or "ollama",
                base_url=m.baseurl,
            )

            content = [{"type": "text", "text": prompt}]

            if files and m.multimodal:
                for f in files:
                    content.append({
                        "type": "image_url",
                        "image_url": {
                            "url": "data:image/png;base64," + cls._img(f)
                        }
                    })

            messages = [
                {"role": "system", "content": cls.system},
                *cls.history,
                {"role": "user", "content": content},
            ]

            reply = client.chat.completions.create(
                model=m.model,
                messages=messages,
            ).choices[0].message.content or ""

        cls.history.extend([
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": reply},
        ])

        cls.save()

        return reply

    @classmethod
    def save(cls):

        if not cls.memory_file:
            return

        with open(cls.memory_file, "w", encoding="utf-8") as f:
            json.dump(
                cls.history,
                f,
                ensure_ascii=False,
                indent=2,
            )

    @classmethod
    def load(cls):

        if not cls.memory_file:
            return

        if os.path.exists(cls.memory_file):
            with open(cls.memory_file, encoding="utf-8") as f:
                cls.history = json.load(f)

    @classmethod
    def launch(cls, lan_discoverable=False):

        cls.load()

        from .ui import launch

        launch(
            lan_discoverable=lan_discoverable
        )