"""Bitacora CSV de corridas del LLM (results/llm_runs.csv, spec 006)."""
import csv
from pathlib import Path

FIELDS = ["provider", "prompt_variant", "valid_first_try", "valid_final", "attempts",
          "off_palette_colors", "missing_components", "time_s", "tokens", "status"]


def append_llm_run(path: Path, row: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    is_new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        if is_new:
            writer.writeheader()
        writer.writerow(row)
