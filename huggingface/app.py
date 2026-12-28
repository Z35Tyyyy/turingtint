"""Model API for the hybrid detector on a Hugging Face ZeroGPU Space. The website is on Render."""
import os

os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")

import spaces  # Must come before anything that initializes CUDA.
import gradio as gr

from detector_models.hybrid import DEFAULT_MEMBERS, HybridDetector
from detector_models.pretrained import download_model
from turingtint.hybrid_spans import analyze_spans, signal_label

MAX_CHARS = 20_000
MIN_WORDS = 8

for member in DEFAULT_MEMBERS:
    download_model(member)  # Pinned revision, size and hash; skipped when already present.
# ZeroGPU reports CUDA as available here and moves the weights on the first GPU call.
DETECTOR = HybridDetector(device="auto")


@spaces.GPU(duration=30)
def predict(text):
    document = DETECTOR.predict([{"id": "space", "text": text}])[0]
    return document, analyze_spans(text, DETECTOR, document)


def detect(text: str) -> dict:
    """Score a passage and its sentences with both pretrained models."""
    text = text or ""
    # Checked outside the GPU function, so rejected input uses no visitor quota.
    if len(text.split()) < MIN_WORDS:
        raise gr.Error(f"Enter at least {MIN_WORDS} words.")
    if len(text) > MAX_CHARS:
        raise gr.Error(f"Use at most {MAX_CHARS:,} characters.")
    if "\x00" in text or any(0xD800 <= ord(c) <= 0xDFFF for c in text):
        raise gr.Error("The text contains characters that cannot be processed.")
    document, sentences = predict(text)
    return {"label": signal_label(document), "document": document, "sentences": sentences}


# ZeroGPU supports only Gradio Spaces, so Gradio serves the API without a user interface.
with gr.Blocks(title="TuringTint model API") as demo:
    gr.Markdown("TuringTint model API. Use the website at https://turingtint.onrender.com")
    gr.api(detect, api_name="detect")

if __name__ == "__main__":
    demo.launch()
