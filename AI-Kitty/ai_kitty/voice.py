from __future__ import annotations

import os
import re
import wave
import tempfile
import threading
from pathlib import Path

import requests
import sounddevice as sd
import soundfile as sf

from faster_whisper import WhisperModel
from piper import PiperVoice


class Voice:

    whisper = None
    en = None
    hi = None

    enabled = True
    speaking = False

    ROOT = Path.home()/".cache"/"ai_kitty"

    URLS = {
        "en": "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/",
        "hi": "https://huggingface.co/rhasspy/piper-voices/resolve/main/hi/hi_IN/pratham/medium/",
    }

    FILES = {
        "en": ("en_US-lessac-medium.onnx", "en_US-lessac-medium.onnx.json"),
        "hi": ("hi_IN-pratham-medium.onnx", "hi_IN-pratham-medium.onnx.json"),
    }

    @classmethod
    def enable(cls, value=True):
        cls.enabled = value

    @classmethod
    def _download(cls, url, path):
        if path.exists():
            return

        path.parent.mkdir(parents=True, exist_ok=True)

        r = requests.get(url, stream=True, timeout=60)
        r.raise_for_status()

        with open(path, "wb") as f:
            for chunk in r.iter_content(8192):
                f.write(chunk)

    @classmethod
    def load(cls):

        if cls.en and cls.hi:
            return

        cls.ROOT.mkdir(parents=True, exist_ok=True)

        for lang in ("en", "hi"):

            model = cls.ROOT / f"{lang}.onnx"
            config = cls.ROOT / f"{lang}.onnx.json"

            if not model.exists():
                cls._download(cls.URLS[lang] + cls.FILES[lang][0], model)

            if not config.exists():
                cls._download(cls.URLS[lang] + cls.FILES[lang][1], config)

            voice = PiperVoice.load(model, config)

            if lang == "en":
                cls.en = voice
            else:
                cls.hi = voice

    @classmethod
    def whisper_model(cls):
        if cls.whisper is None:
            cls.whisper = WhisperModel(
                "base",
                device="cpu",
                compute_type="int8",
            )

    @staticmethod
    def clean(text):

        text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
        text = re.sub(r"`.*?`", "", text, flags=re.S)
        text = re.sub(r"\*\*|__|#+|[*_~]", "", text)
        text = re.sub(r"http\S+", "", text)
        text = re.sub(r"[^\w\s.,?!\u0900-\u097F]", " ", text)

        return " ".join(text.split())

    @staticmethod
    def detect(text):
        return "hi" if re.search(r"[\u0900-\u097F]", text) else "en"

    @classmethod
    def speak(cls, text):

        if not cls.enabled:
            return

        if cls.speaking:
            cls.stop()

        cls.load()

        text = cls.clean(text)

        if not text:
            return

        cls.speaking = True

        voice = cls.hi if cls.detect(text) == "hi" else cls.en

        def worker():

            wav_path = None

            try:

                with tempfile.NamedTemporaryFile(
                    suffix=".wav",
                    delete=False,
                ) as f:
                    wav_path = f.name

                with wave.open(wav_path, "wb") as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(22050)

                    for chunk in voice.synthesize(text):
                        wav.writeframes(chunk.audio_int16_bytes)

                data, rate = sf.read(wav_path)

                sd.play(data, rate)
                sd.wait()

            finally:

                cls.speaking = False

                if wav_path and os.path.exists(wav_path):
                    os.remove(wav_path)

        threading.Thread(target=worker, daemon=True).start()

    @classmethod
    def stop(cls):
        sd.stop()
        cls.speaking = False

    @classmethod
    def listen(cls, audio):

        cls.whisper_model()

        segs, _ = cls.whisper.transcribe(
            audio,
            beam_size=1,
        )

        return "".join(s.text for s in segs).strip()


voice = Voice