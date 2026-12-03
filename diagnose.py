
from llm import ask_json


def solve_reference(question):
    """
    Generate a correct reference solution.
    This result must remain hidden from the student.
    """

    prompt = f"""
You are a careful Class 10 mathematics teacher.

Solve the given maths question correctly, showing the solution
as a sequence of short, logical steps.

Return valid JSON in this exact format:

{{
    "steps": [
        "First mathematical step",
        "Second mathematical step"
    ],
    "final_answer": "Final answer"
}}

Rules:
- Check every calculation carefully.
- Use a suitable method for the question.
- Keep each step clear and concise.
- Return only valid JSON.
- Do not include explanations outside the JSON.

QUESTION:
{question}
"""

    result = ask_json(prompt=prompt, temperature=0)

    if not isinstance(result.get("steps"), list) or not result["steps"]:
        raise ValueError("Could not generate a valid reference solution.")

    if not result.get("final_answer"):
        raise ValueError("Reference solution is missing its final answer.")

    return {
        "steps": result["steps"],
        "final_answer": result["final_answer"]
    }


def diagnose(question, student_steps, reference):
    """
    Find the first genuinely incorrect student step.

    Later steps should be judged based on the student's previous
    working, so one early mistake does not make every later step wrong.
    """

    student_work = "\n".join(
        f"Step {step['n']}: {step['text']}"
        for step in student_steps
    )

    reference_work = "\n".join(
        f"Step {i + 1}: {step}"
        for i, step in enumerate(reference["steps"])
    )

    prompt = f"""
You are a careful and fair Class 10 mathematics teacher.

Your task is to identify the FIRST mathematically incorrect
step in the student's solution.

QUESTION:
{question}

HIDDEN REFERENCE SOLUTION:
{reference_work}

HIDDEN REFERENCE FINAL ANSWER:
{reference["final_answer"]}

STUDENT'S WORK:
{student_work}

Return valid JSON in this exact format:

{{
    "is_correct": false,
    "first_wrong_step": 2,
    "error_type": "Calculation error",
    "why_wrong": "A short explanation of the mistake.",
    "correct_step": "The mathematically correct version of this one step.",
    "misconception": "The concept the student needs to understand.",
    "later_steps_follow_from_error": true,
    "final_answer_note": ""
}}

IMPORTANT RULES:

1. Check the student's steps in order.
2. Identify only the FIRST genuinely incorrect step.
3. Do not require the student's method or wording to match
   the reference solution exactly.
4. Accept mathematically equivalent methods and expressions.
5. If an early calculation or sign error occurs, judge later
   steps based on the student's own previous result.
6. Do not mark a later step wrong merely because it follows
   logically from the student's earlier mistake.
7. If all shown steps are mathematically valid, set
   first_wrong_step to null and is_correct to true.
8. If all shown steps are valid but the final answer is wrong
   or missing, set first_wrong_step to null and is_correct
   to false. Explain this in final_answer_note.
9. Never invent a wrong step.
10. Keep why_wrong and misconception short and simple.
11. correct_step must contain only the correction for the
    first wrong step, not the entire solution.
12. Return JSON only.

The student's step numbers are the numbers shown above.
Use one of those exact numbers for first_wrong_step.
"""

    result = ask_json(prompt=prompt, temperature=0)

    required_fields = [
        "is_correct",
        "first_wrong_step",
        "error_type",
        "why_wrong",
        "correct_step",
        "misconception",
        "later_steps_follow_from_error",
        "final_answer_note"
    ]

    for field in required_fields:
        if field not in result:
            raise ValueError(
                f"Diagnosis response is missing: {field}"
            )

    wrong_step = result["first_wrong_step"]
    valid_steps = [step["n"] for step in student_steps]

    if wrong_step is not None and wrong_step not in valid_steps:
        raise ValueError("AI returned an invalid step number.")

    if result["is_correct"] and wrong_step is not None:
        raise ValueError("Inconsistent diagnosis response.")

    return {
        "is_correct": result["is_correct"],
        "first_wrong_step": wrong_step,
        "error_type": result["error_type"],
        "explanation": result["why_wrong"],
        "concept_to_revisit": result["misconception"],
        "correct_step": result["correct_step"],
        "misconception": result["misconception"],
        "later_steps_follow_from_error": result[
            "later_steps_follow_from_error"
        ],
        "final_answer_note": result["final_answer_note"]
    }

