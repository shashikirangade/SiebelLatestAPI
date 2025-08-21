# siebel_generator.py
import os
import re
from pathlib import Path
from openai_api_handler import call_openai_api

def extract_block(text: str, lang: str) -> str:
    """Extract the first fenced code block of a given language."""
    pattern = rf"```{lang}\s+([\s\S]*?)```"
    match = re.search(pattern, text, re.IGNORECASE)
    return match.group(1).strip() if match else ""

def parse_fenced_sections(raw: str) -> tuple[str, str, str]:
    """Return (json, html, css) blocks from raw output."""
    return extract_block(raw, "json"), extract_block(raw, "html"), extract_block(raw, "css")

def process_siebel_conversion(image_path: str, out_dir: str, model: str = "gpt-5", max_completion_tokens: int = 6000) -> dict:
    """
    Run the OpenAI conversion. If it fails, write fallback files.
    Returns dict of file paths.
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    raw = call_openai_api(Path(image_path), model, max_completion_tokens)
    raw_file = out / "raw_response.txt"

    if not raw:
        # API call failed – write a clear error
        error_msg = (
            "Conversion failed due to network or API error. "
            "Please check your API key, quota, or network connectivity."
        )
        raw_file.write_text(error_msg, "utf-8")
        # Fallback HTML
        html_text = f"<html><body><h2>Conversion failed</h2><p>{error_msg}</p></body></html>"
        (out / "generated.html").write_text(html_text, "utf-8")
        (out / "style.css").write_text("body { background:#111; color:#eee; font-family:Arial,sans-serif; }", "utf-8")
        (out / "manifest.json").write_text("{}", "utf-8")
    else:
        raw_file.write_text(raw, "utf-8")
        manifest, html, css = parse_fenced_sections(raw)
        (out / "generated.html").write_text(html or "", "utf-8")
        (out / "style.css").write_text(css or "", "utf-8")
        (out / "manifest.json").write_text(manifest or "{}", "utf-8")

    return {
        "raw": str(raw_file),
        "html": str(out / "generated.html"),
        "css": str(out / "style.css"),
        "json": str(out / "manifest.json"),
    }
