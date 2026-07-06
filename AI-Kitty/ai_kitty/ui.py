from __future__ import annotations

import gradio as gr

from .ai import AI
from .voice import Voice


def chat(message, history, model):

    reply = AI.ask(
        prompt=message["text"],
        files=message.get("files"),
        model=model,
    )


    if AI.use_voice:
        Voice.speak(reply)

    return reply


def build_ui():

    models = list(AI.models.keys())

    with gr.Blocks(
    title=AI.title,
    ) as demo:

        gr.Markdown(f"# 🤖 {AI.title}")

        model = gr.Dropdown(
            choices=models,
            value=models[0] if models else None,
            label="Model",
        )

        gr.ChatInterface(
            fn=chat,
            multimodal=AI.use_images,
            additional_inputs=[model],
            textbox=gr.MultimodalTextbox(
                file_types=["image"] if AI.use_images else None
            ),
        )

        with gr.Row():

            voice = gr.Checkbox(
                value=AI.use_voice,
                label="🔊 Voice",
            )

            image = gr.Checkbox(
                value=AI.use_images,
                label="🖼 Images",
            )

        def set_voice(v):
            AI.voice(v)
            Voice.enable(v)

        def set_images(v):
            AI.multimodal(v)

        voice.change(set_voice, voice)
        image.change(set_images, image)

    return demo


def launch(lan_discoverable=False):

    demo = build_ui()

    demo.launch(
        server_name="0.0.0.0" if lan_discoverable else "127.0.0.1",
        server_port=7860,
        share=False,
        inbrowser=True,
        show_error=True,
    )