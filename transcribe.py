
from PIL import Image, ImageOps

from llm import ask_json


PROMPT = """
You are an expert at reading handwritten Class 10 mathematics work.

Read the uploaded photograph carefully.

Return ONLY a JSON object in this exact format:

{
    "question": "The original maths question",
    "steps": [
        {
            "n": 1,
            "text": "First line written by the student"
        },
        {
            "n": 2,
            "text": "Second line written by the student"
        }
    ],
    "student_final_answer": "The final answer written by the student"
}

STRICT RULES:

1. Transcribe EXACTLY what the student wrote.
2. Never correct mathematical mistakes.
3. Never solve the question yourself.
4. Keep every handwritten working line separate.
5. Preserve the original order of steps.
6. Use [unclear] if handwriting cannot be read.
7. Do not invent missing steps.
8. Write mathematical expressions in plain text.
   Example: x^2 - 5x + 6 = 0
"""


def prepare_image(image):
    """Prepare the uploaded image for AI processing."""

    image = ImageOps.exif_transpose(image)

    image = image.convert("RGB")

    image.thumbnail((1600, 1600))

    return image


def transcribe(image):
    """Read the student's handwritten maths solution."""

    prepared_image = prepare_image(image)

    data = ask_json(
        prompt=PROMPT,
        image=prepared_image,
        temperature=0
    )

    steps = []

    for i, step in enumerate(data.get("steps", []), start=1):

        if isinstance(step, dict):
            text = step.get("text", "")
        else:
            text = str(step)

        steps.append({
            "n": i,
            "text": str(text)
        })

    return {
        "question": str(data.get("question", "")),
        "steps": steps,
        "student_final_answer": str(
            data.get("student_final_answer", "")
        )
    }

