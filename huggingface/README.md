---
title: TuringTint
emoji: 🖋️
colorFrom: green
colorTo: yellow
sdk: gradio
sdk_version: 6.17.3
python_version: "3.12"
app_file: app.py
short_description: Experimental AI-writing signals from two models
models:
  - rasbt/ai-text-detector-distilbert
  - rasbt/ai-text-detector-modernbert
---

# TuringTint

This Space runs the TuringTint hybrid detector on ZeroGPU. It averages two pretrained
models and highlights sentences where they agree or disagree.

**The accuracy of this detector has not been measured.** The score is an experimental
index. It is not the percentage of AI-written text, and it does not prove authorship.

The app downloads both models at startup and checks each file against a pinned hash.
It does not save submitted text. Hugging Face applies its own data policies.

Source: https://github.com/Z35Tyyyy/turingtint
