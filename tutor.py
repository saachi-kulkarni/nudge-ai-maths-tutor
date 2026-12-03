
from llm import ask_json


def normalize(text):
    """Normalize text for basic answer-leak checking."""
    return "".join(
        character.lower()
        for character in str(text)
        if character.isalnum()
    )


def contains_hidden_answer(message, final_answer=None, correct_step=None):
    """Check whether a response directly reveals a hidden answer."""
    message_normalized = normalize(message)

    for value in [final_answer, correct_step]:
        hidden_normalized = normalize(value or "")

        if (
            len(hidden_normalized) >= 6
            and hidden_normalized in message_normalized
        ):
            return True

    return False


def safe_fallback(language, hint_level):
    """Return a safe fallback in the selected language."""
    fallbacks = {
        "English": {
            "hint": (
                "Look carefully at the operation in this step. "
                "Check whether it preserves the original equation."
            ),
            "encouragement": "Take your time. You can work it out!",
            "next_action": "Which part would you like to check first?"
        },
        "Hindi": {
            "hint": (
                "इस चरण में किए गए गणितीय क्रिया को ध्यान से देखो। "
                "जाँचो कि क्या इससे मूल समीकरण सही रहता है।"
            ),
            "encouragement": "जल्दी मत करो। तुम इसे हल कर सकते हो!",
            "next_action": "तुम सबसे पहले किस भाग की जाँच करना चाहोगे?"
        },
        "Kannada": {
            "hint": (
                "ಈ ಹಂತದಲ್ಲಿ ಮಾಡಿದ ಗಣಿತದ ಕ್ರಿಯೆಯನ್ನು ಗಮನವಿಟ್ಟು ನೋಡಿ. "
                "ಇದರಿಂದ ಮೂಲ ಸಮೀಕರಣ ಸರಿಯಾಗಿಯೇ ಉಳಿದಿದೆಯೇ ಎಂದು ಪರಿಶೀಲಿಸಿ."
            ),
            "encouragement": "ಆತುರಪಡಬೇಡಿ. ನೀವು ಇದನ್ನು ಕಂಡುಹಿಡಿಯಬಹುದು!",
            "next_action": "ನೀವು ಮೊದಲು ಯಾವ ಭಾಗವನ್ನು ಪರಿಶೀಲಿಸಲು ಬಯಸುತ್ತೀರಿ?"
        }
    }

    selected = fallbacks.get(language, fallbacks["English"])

    return {
        "hint": selected["hint"],
        "encouragement": selected["encouragement"],
        "next_action": selected["next_action"],
        "needs_simpler_explanation": False
    }


def generate_hint(
    question,
    wrong_step,
    error_explanation,
    hint_level=1,
    previous_hints=None,
    confused=False,
    final_answer=None,
    correct_step=None,
    language="English"
):
    """Generate one hint using the four-level hint ladder."""
    previous_hints = previous_hints or []

    level_instructions = {
        1: (
            "LOCATION HINT: Point to the exact part the student "
            "should examine. Do not explain how to correct it."
        ),
        2: (
            "GUIDING QUESTION: Ask one useful question that helps "
            "the student think about the mathematical idea."
        ),
        3: (
            "CONCEPT CONNECTION: Explain the mathematical concept "
            "using the student's original expression and exact numbers. "
            "Do not introduce a different expression or unrelated numbers. "
            "Help the student understand what to check without revealing "
            "the corrected step or solving the question."
        ),
        4: (
            "ONE-STEP GUIDANCE: Guide the student through the "
            "incorrect step using the original numbers. Give "
            "only a small prompt, not the complete corrected step."
        )
    }

    hint_level = max(1, min(int(hint_level), 4))

    style = (
        "Use very simple language and tiny steps."
        if confused
        else "Use simple Class 10 level language."
    )

    prompt = f"""
You are Nudge, a patient mathematics tutor.

ORIGINAL QUESTION:
{question}

STUDENT'S INCORRECT STEP:
{wrong_step}

PRIVATE ERROR EXPLANATION:
{error_explanation}

HINT LEVEL:
{hint_level}

INSTRUCTION FOR THIS LEVEL:
{level_instructions[hint_level]}

PREVIOUS HINTS:
{previous_hints}

RESPONSE LANGUAGE:
{language}

IMPORTANT RULES:

1. Write every response field in {language}.
2. Give exactly one useful hint.
3. Follow the instruction for the current hint level.
4. Never reveal the final answer.
5. Never write the complete corrected step.
6. Never solve the entire question.
7. Do not repeat previous hints.
8. Use simple, student-friendly language.
9. Keep the response short.
10. Do not include English translations unless English is selected.
11. At Level 3, use only the original question and student's
    actual expressions. Never invent unrelated expressions.
12. {style}

Return valid JSON only:

{{
    "hint": "One helpful hint",
    "encouragement": "A short encouraging message",
    "next_action": "One small action for the student",
    "needs_simpler_explanation": false
}}
"""

    result = ask_json(prompt=prompt, temperature=0)

    required = [
        "hint",
        "encouragement",
        "next_action",
        "needs_simpler_explanation"
    ]

    for field in required:
        if field not in result:
            raise ValueError(f"Hint response is missing: {field}")

    message = " ".join([
        str(result["hint"]),
        str(result["encouragement"]),
        str(result["next_action"])
    ])

    if contains_hidden_answer(
        message,
        final_answer=final_answer,
        correct_step=correct_step
    ):
        return safe_fallback(language, hint_level)

    return result


def classify_student_reply(
    student_reply,
    correct_step,
    question,
    hint_level=1,
    language="English"
):
    """Classify the student's understanding."""
    if not student_reply or not student_reply.strip():
        return {
            "status": "confused",
            "reason": "No response was entered."
        }

    prompt = f"""
You are a careful mathematics teacher.

ORIGINAL QUESTION:
{question}

STUDENT'S RESPONSE:
{student_reply}

PRIVATE CORRECT STEP FOR EVALUATION ONLY:
{correct_step}

CURRENT HINT LEVEL:
{hint_level}

RESPONSE LANGUAGE:
{language}

Classify the student's response into exactly ONE category:

1. fixed:
The student has correctly understood and fixed the mistake.

2. partial:
The student has identified a valid mathematical idea or
a correct part of the process but has not completed the reasoning.

3. wrong:
The student's mathematical reasoning is incorrect or unrelated.

4. confused:
The student explicitly says they do not understand, asks for
simpler help, or expresses that they are stuck.

IMPORTANT:
- Do not classify a valid partial mathematical idea as wrong.
- Judge mathematical meaning, not exact wording.
- Do not reveal the correct step.
- Do not solve the question.
- Keep the reason short.

Return JSON only:

{{
    "status": "partial",
    "reason": "A short explanation of the classification"
}}
"""

    result = ask_json(prompt=prompt, temperature=0)

    allowed = {"fixed", "partial", "wrong", "confused"}
    status = result.get("status", "").lower().strip()

    if status not in allowed:
        raise ValueError("Student reply classification was invalid.")

    return {
        "status": status,
        "reason": result.get("reason", "")
    }


def assess_teach_back(
    question,
    concept,
    student_explanation,
    language="English"
):
    """Assess how well the student explains the mathematical concept."""

    if not student_explanation or not student_explanation.strip():
        raise ValueError("Please enter your explanation first.")

    prompt = f"""
You are Nudge, a patient mathematics teacher.

Your task is to assess a student's understanding using
their own explanation of a mathematical concept.

ORIGINAL QUESTION:
{question}

CONCEPT THE STUDENT NEEDS TO UNDERSTAND:
{concept}

STUDENT'S OWN EXPLANATION:
{student_explanation}

RESPONSE LANGUAGE:
{language}

Assess the student's explanation.

Choose exactly one understanding level:

1. good:
The student explains the main concept correctly in their own words.

2. developing:
The student understands part of the concept but misses an
important detail or gives an incomplete explanation.

3. needs_practice:
The explanation shows a misunderstanding or does not explain
the concept correctly.

Provide:

- understanding_level: good, developing, or needs_practice
- misconception_summary: A short description of what the student
  misunderstood. If there is no clear misconception, say so.
- feedback: Encouraging feedback about their explanation.
- next_action: One small task to improve their understanding.

IMPORTANT RULES:

1. Write every response field in {language}.
2. Judge mathematical meaning, not exact wording.
3. Be supportive and never shame the student.
4. Do not reveal the hidden correct step.
5. Do not reveal the final answer.
6. Do not solve the original question.
7. Do not invent mistakes that are not present in the explanation.
8. Keep all responses short and student-friendly.

Return valid JSON only:

{{
    "understanding_level": "developing",
    "misconception_summary": "A short summary",
    "feedback": "Encouraging feedback",
    "next_action": "One small task"
}}
"""

    result = ask_json(prompt=prompt, temperature=0)

    allowed = {"good", "developing", "needs_practice"}

    level = (
        result.get("understanding_level", "")
        .lower()
        .strip()
    )

    if level not in allowed:
        raise ValueError("Teach-Back assessment returned an invalid level.")

    required = [
        "misconception_summary",
        "feedback",
        "next_action"
    ]

    for field in required:
        if not result.get(field):
            raise ValueError(
                f"Teach-Back response is missing: {field}"
            )

    return {
        "understanding_level": level,
        "misconception_summary": result["misconception_summary"],
        "feedback": result["feedback"],
        "next_action": result["next_action"]
    }


def handle_confusion(student_message):
    """Detect common expressions of confusion."""
    message = (student_message or "").strip().lower()

    confusion_phrases = [
        "i don't know",
        "i dont know",
        "i do not know",
        "i don't understand",
        "i dont understand",
        "i do not understand",
        "i am confused",
        "i'm confused",
        "confused",
        "help me",
        "explain again",
        "explain it simply",
        "explain more simply",
        "simpler",
        "i give up",
        "stuck"
    ]

    is_confused = any(
        phrase in message for phrase in confusion_phrases
    )

    return {
        "is_confused": is_confused,
        "reason": (
            "The student appears confused."
            if is_confused
            else "The student may be attempting the question."
        )
    }


def explain_confusion(
    question,
    student_message,
    language="English"
):
    """Explain the specific difficulty in simple language."""
    prompt = f"""
You are Nudge, a patient Class 10 mathematics teacher.

ORIGINAL QUESTION:
{question}

STUDENT'S DIFFICULTY:
{student_message}

RESPONSE LANGUAGE:
{language}

INSTRUCTIONS:

1. Write both response fields in {language}.
2. Explain only the specific difficulty mentioned.
3. Connect the explanation to the original question.
4. Use very simple language.
5. Break the idea into small steps.
6. Use a different, small example if helpful.
7. Do not discuss unrelated topics.
8. Do not give the complete solution.
9. Do not reveal the final answer.
10. Do not write the complete corrected original step.
11. End with one small task for the student.
12. Keep the explanation encouraging and concise.

Return valid JSON only:

{{
    "explanation": "A simple explanation",
    "next_action": "One small task for the student"
}}
"""

    result = ask_json(prompt=prompt, temperature=0)

    if not result.get("explanation"):
        raise ValueError("Nudge could not generate an explanation.")

    if not result.get("next_action"):
        raise ValueError("Nudge did not provide the next step.")

    return result

