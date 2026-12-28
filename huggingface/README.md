---
title: TuringTint
emoji: 🖋️
colorFrom: green
colorTo: yellow
sdk: gradio
sdk_version: 6.17.3
python_version: "3.12"
app_file: app.py
short_description: Model API for the TuringTint website
models:
  - rasbt/ai-text-detector-distilbert
  - rasbt/ai-text-detector-modernbert
---

# TuringTint model API

This Space runs only the two TuringTint detector models on ZeroGPU. It has no user
interface. The website at https://turingtint.onrender.com calls it.

**The accuracy of this detector has not been measured.** A score is an experimental
index. It is not the percentage of AI-written text, and it does not prove authorship.

## Endpoint

`POST /gradio_api/call/detect` with `{"data": ["your text"]}` returns an `event_id`.
`GET /gradio_api/call/detect/{event_id}` then streams the result as JSON with `label`,
`document` and `sentences`. Send 8 words to 20,000 characters of English text.

The app downloads both models at startup and checks each file against a pinned hash.
It does not save submitted text. Hugging Face applies its own data policies.

Source: https://github.com/Z35Tyyyy/turingtint
