# openai_api_handler.py
import base64
import os
from pathlib import Path
from openai import OpenAI

def encode_image_to_base64(image_path: Path) -> str:
    """Read image and return a data URI suitable for OpenAI’s API."""
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    return f"data:image/png;base64,{b64}"

def call_openai_api(image_path: Path, model: str, max_completion_tokens: int) -> str:
    """
    Attempt to call the OpenAI API. If the call fails (e.g. network off),
    return None so the caller can handle fallback.
    """
    client = OpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        organization=os.getenv("OPENAI_ORGANIZATION") or os.getenv("OPENAI_ORG"),
        project=os.getenv("OPENAI_PROJECT"),
    )

    data_uri = encode_image_to_base64(image_path)
    instructions = (
        "You are a UI conversion assistant. Convert the screenshot into high-fidelity HTML and CSS.\n"
        "Return ONLY THREE fenced code blocks in this order:\n"
        "1) ```json ...``` with regions including `name`, `role`, and CSS selector if applicable\n"
        "2) ```html ...``` semantic HTML5 using flex/grid layout\n"
        "3) ```css ...``` styled to match dark theme\n"
        "Do not include any prose outside these code blocks."
    )

    try:
        response = client.chat.completions.create(
            model=model,
            max_completion_tokens=max_completion_tokens,
            messages=[
                {"role": "system", "content": instructions},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Convert this screenshot to HTML, CSS, and a Siebel manifest."},
                        {"type": "image_url", "image_url": {"url": data_uri}},
                    ],
                },
            ],
        )
    except Exception as e:
        # When offline or quota issues, return None to trigger fallback
        return None

    if not response.choices:
        return None

    return response.choices[0].message.content or ""
