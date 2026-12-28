"""Gradio entry point for the hybrid detector on a Hugging Face ZeroGPU Space."""
import os

os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")

import spaces  # Must come before anything that initializes CUDA.
import gradio as gr

from detector_models.hybrid import DEFAULT_MEMBERS, HybridDetector
from detector_models.pretrained import download_model
from turingtint.hybrid_spans import analyze_spans, signal_label

MAX_CHARS = 20_000
MIN_WORDS = 8
NAMES = {"distilbert": "DistilBERT", "modernbert": "ModernBERT"}
LABELS = {"stronger": "Both lean AI", "weaker": "Both lean human",
          "disagree": "Models disagree", "uncertain": "Uncertain"}
COLORS = {"Both lean AI": "#f0b795", "Both lean human": "#a9d4b4",
          "Models disagree": "#c9b3e6", "Uncertain": "#e6d68a"}

for member in DEFAULT_MEMBERS:
    download_model(member)  # Pinned revision, size and hash; skipped when already present.
# ZeroGPU reports CUDA as available here and moves the weights on the first GPU call.
DETECTOR = HybridDetector(device="auto")


@spaces.GPU(duration=30)
def predict(text):
    document = DETECTOR.predict([{"id": "space", "text": text}])[0]
    return document, analyze_spans(text, DETECTOR, document)


def highlight(text, segments):
    """Turn UTF-16 sentence offsets into the (text, label) pairs Gradio expects."""
    raw = text.encode("utf-16-le")
    pairs, position = [], 0
    for segment in segments:
        start, end = segment["start"], segment["end"]
        if start > position:
            pairs.append((raw[position * 2:start * 2].decode("utf-16-le"), None))
        pairs.append((raw[start * 2:end * 2].decode("utf-16-le"), LABELS.get(segment["label"])))
        position = end
    if position * 2 < len(raw):
        pairs.append((raw[position * 2:].decode("utf-16-le"), None))
    return pairs


def check(text):
    text = text or ""
    # Checked outside the GPU function, so rejected input uses no visitor quota.
    if len(text.split()) < MIN_WORDS:
        raise gr.Error(f"Enter at least {MIN_WORDS} words.")
    if len(text) > MAX_CHARS:
        raise gr.Error(f"Use at most {MAX_CHARS:,} characters.")
    if "\x00" in text or any(0xD800 <= ord(c) <= 0xDFFF for c in text):
        raise gr.Error("The text contains characters that cannot be processed.")
    return predict(text)


def detect(text: str) -> dict:
    """JSON endpoint used by the TuringTint website."""
    document, spans = check(text)
    return {"label": signal_label(document), "document": document, "sentences": spans}


def analyze(text):
    document, spans = check(text)
    lines = [f"### Experimental index: {document['score_ai']:.2f}",
             "0 leans human and 1 leans AI. This is **not** the percentage of AI-written text.", ""]
    if document["disagreement"]:
        lines += ["**The two models disagree, so treat this result as inconclusive.**", ""]
    lines += ["| Model | Score | Tokens read |", "|---|---|---|"]
    lines += [f"| {NAMES[c['member']]} | {c['score_ai']:.2f} | {c['input_tokens']:,} of {c['original_tokens']:,} |"
              for c in document["components"]]
    if not document["coverage_complete"]:
        lines += ["", "At least one model read only the beginning of this passage."]
    return "\n".join(lines), highlight(text, spans["segments"])


with gr.Blocks(title="TuringTint") as demo:
    gr.Markdown("# TuringTint\n"
                "Experimental AI-writing signals from two pretrained models. "
                "**Accuracy has not been measured. Do not use a result as proof of who wrote a text.**")
    passage = gr.Textbox(label="Your writing", lines=10, max_length=MAX_CHARS,
                         placeholder="Paste at least one full paragraph of English text.")
    button = gr.Button("Check text", variant="primary")
    summary = gr.Markdown()
    sentences = gr.HighlightedText(label="Sentence signals", color_map=COLORS, show_legend=True)
    gr.Markdown("Each sentence is scored separately, and short sentences are unreliable. "
                "Unmarked sentences were not scored. Your text is sent to this Hugging Face Space "
                "for processing, and this app does not save it.")
    button.click(analyze, passage, [summary, sentences], api_name="analyze", concurrency_id="detector")
    gr.api(detect, api_name="detect", concurrency_id="detector")

if __name__ == "__main__":
    demo.launch()
