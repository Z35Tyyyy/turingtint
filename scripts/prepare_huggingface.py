"""Copy only the files the Hugging Face Space needs into a new folder."""
from datetime import datetime
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent.parent
FILES = {
    "huggingface/app.py": "app.py",
    "huggingface/README.md": "README.md",
    "huggingface/requirements.txt": "requirements.txt",
    **{name: name for name in (
        "detector_models/__init__.py", "detector_models/hybrid.py", "detector_models/mage.py",
        "detector_models/pretrained.py", "detector_models/pretrained-pins.json",
        "turingtint/__init__.py", "turingtint/hybrid_spans.py")},
}


def main():
    target = ROOT / "outputs" / f"huggingface-space-{datetime.now():%Y%m%d-%H%M%S}"
    target.mkdir(parents=True)
    for source, destination in FILES.items():
        path = target / destination
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / source, path)
    print(target)


if __name__ == "__main__":
    main()
