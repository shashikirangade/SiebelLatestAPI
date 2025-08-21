# main_router.py
import os
import json
import shutil
from pathlib import Path
from datetime import datetime
from flask import (
    Flask, request, render_template, send_file, jsonify, abort
)
from werkzeug.utils import secure_filename

# Use your existing logic module (unchanged)
from siebel_generator import process_siebel_conversion

APP_ROOT = Path(__file__).parent.resolve()
UPLOAD_ROOT = APP_ROOT / "uploads"
OUTPUT_ROOT = APP_ROOT / "output"
UPLOAD_ROOT.mkdir(exist_ok=True)
OUTPUT_ROOT.mkdir(exist_ok=True)

app = Flask(__name__, static_folder="static", template_folder="templates")
app.secret_key = os.environ.get("FLASK_SECRET", "design-to-code-secret")


def _ts_dir() -> Path:
    """Create timestamped output directory."""
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = OUTPUT_ROOT / stamp
    out.mkdir(parents=True, exist_ok=True)
    return out


def _inline_preview_html(out_dir: Path) -> str:
    """Return HTML with CSS inlined so the preview iframe renders correctly."""
    html_path = out_dir / "generated.html"
    css_path = out_dir / "style.css"
    if not html_path.exists():
        return "<!doctype html><html><body><h3>No HTML generated.</h3></body></html>"
    html = html_path.read_text("utf-8", errors="ignore")
    css = css_path.read_text("utf-8", errors="ignore") if css_path.exists() else ""
    # Replace common <link rel="stylesheet" href="style.css"> with inline <style>
    html_inlined = html.replace(
        '<link rel="stylesheet" href="style.css">', f"<style>{css}</style>"
    )
    # If no link tag existed, still add CSS (once) in <head>
    if "<style>" not in html_inlined:
        html_inlined = html_inlined.replace(
            "</head>", f"<style>{css}</style></head>"
        )
    return html_inlined


@app.route("/")
def home():
    # texts from manifest for topbar/submenus, etc.
    mf = (APP_ROOT / "manifest.json")
    strings = json.loads(mf.read_text("utf-8")) if mf.exists() else {}
    return render_template("webtemplates.html", strings=strings)


# -------- API endpoints (AJAX from the UI) -------- #

@app.post("/api/convert")
def api_convert():
    """Upload image, run conversion once, save to a timestamped folder."""
    file = request.files.get("image")
    model = request.form.get("model", "gpt-4o")
    tokens = int(request.form.get("max_tokens", "6000"))

    if not file or file.filename == "":
        return jsonify({"ok": False, "error": "No file selected."}), 400

    filename = secure_filename(file.filename)
    up_path = UPLOAD_ROOT / filename
    file.save(up_path)

    out_dir = _ts_dir()
    # Save a pointer to the source image so "generate again" can reuse it
    (out_dir / "source_image.txt").write_text(str(up_path), "utf-8")

    # Call your logic (unchanged)
    try:
        process_siebel_conversion(str(up_path), str(out_dir), model=model, max_completion_tokens=tokens)
    except Exception as e:
        # Ensure an error is visible in UI
        (out_dir / "raw_response.txt").write_text(f"ERROR: {e}", "utf-8")
        (out_dir / "generated.html").write_text(
            f"<html><body><h2>Conversion failed</h2><p>{e}</p></body></html>", "utf-8"
        )

    return jsonify({"ok": True, "workdir": out_dir.name})


@app.post("/api/retry")
def api_retry():
    """Re-run conversion using the prior uploaded image path (no re-upload)."""
    workdir = request.form.get("workdir", "")
    model = request.form.get("model", "gpt-4o")
    tokens = int(request.form.get("max_tokens", "6000"))
    prev_dir = OUTPUT_ROOT / workdir
    if not prev_dir.exists():
        return jsonify({"ok": False, "error": "Previous session expired."}), 410

    src_file = prev_dir / "source_image.txt"
    if not src_file.exists():
        return jsonify({"ok": False, "error": "No source image found to retry."}), 400

    up_path = Path(src_file.read_text("utf-8").strip())
    if not up_path.exists():
        return jsonify({"ok": False, "error": "Original image missing on disk."}), 400

    out_dir = _ts_dir()
    (out_dir / "source_image.txt").write_text(str(up_path), "utf-8")
    try:
        process_siebel_conversion(str(up_path), str(out_dir), model=model, max_completion_tokens=tokens)
    except Exception as e:
        (out_dir / "raw_response.txt").write_text(f"ERROR: {e}", "utf-8")
        (out_dir / "generated.html").write_text(
            f"<html><body><h2>Conversion failed</h2><p>{e}</p></body></html>", "utf-8"
        )

    return jsonify({"ok": True, "workdir": out_dir.name})


@app.get("/preview/<workdir>")
def preview(workdir: str):
    """Return HTML (with CSS inlined) for iframe preview."""
    out_dir = OUTPUT_ROOT / workdir
    if not out_dir.exists():
        abort(404)
    html = _inline_preview_html(out_dir)
    return html


@app.get("/download/<workdir>/<name>")
def download(workdir: str, name: str):
    """Download raw/HTML/CSS from the run folder."""
    out_dir = OUTPUT_ROOT / workdir
    if not out_dir.exists():
        abort(404)
    allowed = {"raw_response.txt", "generated.html", "style.css", "manifest.json"}
    if name not in allowed:
        abort(404)
    return send_file(out_dir / name, as_attachment=True)


@app.post("/api/generate_siebel")
def api_generate_siebel():
    """
    Placeholder: Generate view/applet webtemplates from generated HTML.
    Hook this to your existing Siebel templating step when ready.
    For now we simply acknowledge and point to the files produced.
    """
    workdir = request.form.get("workdir", "")
    out_dir = OUTPUT_ROOT / workdir
    if not out_dir.exists():
        return jsonify({"ok": False, "error": "Session expired. Re-run conversion."}), 410

    # TODO: integrate your view/applet generation here
    # Return current files as confirmation
    return jsonify({
        "ok": True,
        "message": "Siebel WebTemplates would be generated here.",
        "files": {
            "html": f"/download/{workdir}/generated.html",
            "css": f"/download/{workdir}/style.css",
            "raw": f"/download/{workdir}/raw_response.txt"
        }
    })


if __name__ == "__main__":
    app.run(debug=True)
