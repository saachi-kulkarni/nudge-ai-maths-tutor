import base64
import io
import json
import os

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

VISION_MODEL = os.getenv("GROQ_VISION_MODEL", "qwen/qwen3.8-27b")
TEXT_MODEL = os.getenv("GROQ_TEXT_MODEL", VISION_MODEL)


def get_client():
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY is missing. Check your .env file.")
    return Groq(api_key=key)


def image_to_data_url(image):
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=85)
    encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
    return f"data:image/jpeg;base64,{encoded}"


def ask_json(prompt, image=None, temperature=0):
    client = get_client()

    if image is not None:
        content = [
            {"type": "text", "text": prompt},
            {
                "type": "image_url",
                "image_url": {"url": image_to_data_url(image)}
            }
        ]
        model = VISION_MODEL
    else:
        content = prompt
        model = TEXT_MODEL

    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": content}],
        temperature=temperature,
        max_completion_tokens=800,
        reasoning_effort="none",
        reasoning_format="hidden",
        response_format={"type": "json_object"}
    )

    result = response.choices[0].message.content

    if not result:
        raise ValueError("Groq returned an empty response.")

    try:
        return json.loads(result)
    except json.JSONDecodeError as error:
        raise ValueError("Groq returned invalid or incomplete JSON.") from error
