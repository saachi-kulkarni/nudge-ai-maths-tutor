
import streamlit as st
from PIL import Image

from transcribe import transcribe, pdf_pages_to_images
from diagnose import solve_reference, diagnose
from tutor import (
    generate_hint,
    classify_student_reply,
    handle_confusion,
    explain_confusion,
    assess_teach_back
)
from llm import ask_json


def check_final_answer(question, student_answer, reference_answer):
    """
    Check whether the student's answer is mathematically
    equivalent to the hidden reference answer.
    """

    prompt = f"""
You are a careful mathematics teacher.

QUESTION:
{question}

STUDENT'S FINAL ANSWER:
{student_answer}

CORRECT REFERENCE ANSWER (PRIVATE):
{reference_answer}

TASK:
Decide whether the student's final answer is mathematically
equivalent to the reference answer for the given question.

IMPORTANT RULES:
1. Judge mathematical meaning, not exact wording.
2. Accept equivalent expressions and different answer formats.
3. For equations with multiple solutions, accept the same
   solutions in any order.
4. For example, "x = 3 or x = 2" is equivalent to
   "x = 2 or x = 3".
5. Accept mathematically equivalent fractions, decimals,
   simplified expressions, and valid alternative notation.
6. Do not accept an answer that is only partially correct.
7. If the answer is ambiguous or cannot be verified,
   set is_equivalent to false.
8. Do not reveal the reference answer in your feedback.
9. Do not provide the correct answer or hints.
10. Keep feedback short and student-friendly.

Return valid JSON only:
{{
    "is_equivalent": true,
    "feedback": "Your final answer is mathematically correct!"
}}
"""

    result = ask_json(prompt=prompt, temperature=0)

    if not isinstance(result.get("is_equivalent"), bool):
        raise ValueError("The answer checker returned an invalid result.")

    if not result.get("feedback"):
        raise ValueError("The answer checker did not return feedback.")

    return {
        "is_equivalent": result["is_equivalent"],
        "feedback": result["feedback"]
    }


st.set_page_config(
    page_title="Nudge - AI Maths Tutor",
    page_icon="📘",
    layout="centered"
)

st.title("📘 Nudge - AI Maths Tutor")
st.write(
    "Your friendly AI maths tutor. "
    "Learn from your mistakes, one step at a time!"
)


# ---------------- SESSION STATE ----------------

defaults = {
    "steps": [],
    "question": "",
    "diagnosis": None,
    "reference": None,
    "hints": [],
    "hint_level": 1,
    "confused": False,
    "latest_hint": None,
    "simple_explanation": None,
    "reply_status": None,
    "student_reply": "",
    "language": "English",
    "return_to_problem": False,
    "answer_check_result": None,
    "teach_back_result": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ---------------- RESET ----------------

if st.button("🔄 Start Over", key="start_over_button"):

    for key in list(st.session_state.keys()):
        del st.session_state[key]

    st.rerun()


# ---------------- LANGUAGE ----------------

st.selectbox(
    "Choose your language",
    ["English", "Hindi", "Kannada"],
    key="language"
)


# ---------------- IMAGE OR PDF UPLOAD ----------------

st.divider()
st.header("1. Upload your maths solution")

uploaded_file = st.file_uploader(
    "Upload a photo or PDF of your handwritten maths work",
    type=["png", "jpg", "jpeg", "pdf"],
    key="maths_image_upload"
)

image = None

if uploaded_file:
    try:
        if uploaded_file.name.lower().endswith(".pdf"):
            pages = pdf_pages_to_images(uploaded_file.getvalue())

            if not pages:
                st.error("This PDF does not contain any readable pages.")
            else:
                if len(pages) > 1:
                    st.info("Your PDF has multiple pages. Select the page containing your maths work.")
                    selected_page = st.selectbox(
                        "Choose a PDF page",
                        options=list(range(1, len(pages) + 1)),
                        key="pdf_page_selector"
                    )
                else:
                    selected_page = 1

                image = pages[selected_page - 1]

        else:
            image = Image.open(uploaded_file).convert("RGB")

        if image is not None:
            st.image(
                image,
                caption="Uploaded maths solution",
                width="stretch"
            )

            if st.button("📝 Read My Solution", key="read_solution_button"):
                try:
                    with st.spinner("Reading your handwriting..."):
                        result = transcribe(image)

                    st.session_state.question = result["question"]
                    st.session_state.steps = result["steps"]
                    st.session_state.diagnosis = None
                    st.session_state.reference = None
                    st.session_state.hints = []
                    st.session_state.hint_level = 1
                    st.session_state.confused = False
                    st.session_state.latest_hint = None
                    st.session_state.simple_explanation = None
                    st.session_state.reply_status = None
                    st.session_state.student_reply = ""
                    st.session_state.return_to_problem = False
                    st.session_state.answer_check_result = None
                    st.session_state.teach_back_result = None

                    st.success("Your solution has been transcribed!")

                except Exception as error:
                    st.error(f"Could not read your solution: {error}")

    except Exception as error:
        st.error(f"Could not open this file. Please check that it is a valid image or PDF: {error}")


# ---------------- EDIT TRANSCRIPTION ----------------

if st.session_state.steps:

    st.divider()
    st.header("2. Check your transcribed work")

    st.write(
        "Edit the question and steps if anything "
        "was read incorrectly."
    )

    question = st.text_area(
        "Maths question",
        value=st.session_state.question,
        key="question_input"
    )

    edited_steps = []

    for i, step in enumerate(st.session_state.steps):

        step_text = st.text_area(
            f"Step {i + 1}",
            value=step["text"],
            key=f"student_step_{i}"
        )

        edited_steps.append({
            "n": i + 1,
            "text": step_text
        })

    if st.button("🔍 Check My Work", key="check_work_button"):

        if not question.strip():
            st.warning("Please enter the maths question.")

        elif not edited_steps or any(
            not step["text"].strip() for step in edited_steps
        ):
            st.warning("Please fill in all your steps.")

        else:

            try:
                with st.spinner(
                    "Nudge is carefully checking your work..."
                ):

                    reference = solve_reference(question)

                    result = diagnose(
                        question,
                        edited_steps,
                        reference
                    )

                st.session_state.question = question
                st.session_state.steps = edited_steps
                st.session_state.reference = reference
                st.session_state.diagnosis = result

                st.session_state.hints = []
                st.session_state.hint_level = 1
                st.session_state.confused = False
                st.session_state.latest_hint = None
                st.session_state.simple_explanation = None
                st.session_state.reply_status = None
                st.session_state.student_reply = ""
                st.session_state.return_to_problem = False
                st.session_state.answer_check_result = None
                st.session_state.teach_back_result = None

                st.success("Your work has been checked!")

            except Exception as error:
                st.error(f"Could not check your work: {error}")


# ---------------- SHOW DIAGNOSIS ----------------

if st.session_state.diagnosis:

    result = st.session_state.diagnosis

    st.divider()
    st.header("3. Your results")

    if result["is_correct"]:

        st.success(
            "🎉 Great job! All your shown steps appear correct."
        )

    elif result["first_wrong_step"] is None:

        st.info(
            "Your shown steps appear valid, but there may "
            "be an issue with the final answer."
        )

        if result.get("final_answer_note"):
            st.write(result["final_answer_note"])

    else:

        wrong_step = result["first_wrong_step"]

        st.error(
            f"❌ The first incorrect step is Step {wrong_step}."
        )

        st.write("### Your solution")

        for step in st.session_state.steps:

            if step["n"] == wrong_step:

                st.markdown(
                    f"""
                    <div style="
                        background-color:#ffe5e5;
                        padding:12px;
                        border-left:5px solid red;
                        border-radius:5px;
                        color:#222;
                    ">
                        <b>Step {step['n']} – Incorrect</b><br>
                        {step['text']}
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            else:
                st.write(f"Step {step['n']}: {step['text']}")

        st.write("### 💡 Understand your mistake")
        st.write(result["explanation"])

        st.write("**Concept to revisit:**")
        st.write(result["concept_to_revisit"])

        # ---------------- HINT LADDER ----------------

        st.divider()
        st.header("4. Learn with Nudge")

        st.write(
            f"Hint level: {min(st.session_state.hint_level, 4)} / 4"
        )

        if st.session_state.hint_level <= 4:

            if st.button("💡 Give Me a Hint", key="give_hint_button"):

                try:
                    wrong_step_text = next(
                        step["text"]
                        for step in st.session_state.steps
                        if step["n"] == wrong_step
                    )

                    with st.spinner("Preparing your hint..."):

                        hint = generate_hint(
                            question=st.session_state.question,
                            wrong_step=wrong_step_text,
                            error_explanation=result["explanation"],
                            hint_level=st.session_state.hint_level,
                            previous_hints=st.session_state.hints,
                            confused=st.session_state.confused,
                            final_answer=st.session_state.reference.get(
                                "final_answer", ""
                            ),
                            correct_step=result.get("correct_step", ""),
                            language=st.session_state.language
                        )

                    st.session_state.hints.append(hint["hint"])
                    st.session_state.latest_hint = hint
                    st.session_state.hint_level += 1

                    if hint.get("needs_simpler_explanation"):
                        st.session_state.confused = True

                except Exception as error:
                    st.error(f"Could not generate a hint: {error}")

        else:

            st.info(
                "You've used all four hint levels. "
                "Try correcting your step using what you've learned."
            )

        if st.session_state.latest_hint:

            latest = st.session_state.latest_hint

            st.info(f"💡 **Hint:** {latest['hint']}")
            st.write(f"**Try this:** {latest['next_action']}")
            st.write(latest["encouragement"])


        # ---------------- STUDENT REPLY ----------------

        st.divider()
        st.subheader("5. Your turn")

        student_reply = st.text_area(
            "Try the step yourself. What would you do?",
            key="student_reply_input"
        )

        if st.button("Submit My Reply", key="submit_reply_button"):

            if not student_reply.strip():

                st.warning("Please enter your attempt first.")

            else:

                try:
                    with st.spinner("Checking your understanding..."):

                        reply_result = classify_student_reply(
                            student_reply=student_reply,
                            correct_step=result.get("correct_step", ""),
                            question=st.session_state.question,
                            hint_level=min(
                                st.session_state.hint_level - 1, 4
                            ),
                            language=st.session_state.language
                        )

                    status = reply_result["status"]

                    st.session_state.reply_status = status
                    st.session_state.student_reply = student_reply

                    if status == "fixed":

                        st.success(
                            "Great effort! Nudge thinks you've understood "
                            "the idea. Now try correcting your original step."
                        )

                        st.session_state.return_to_problem = True

                    elif status == "partial":

                        st.info(
                            "You're getting closer! Think about the hint "
                            "again and try to complete your reasoning."
                        )

                    elif status == "wrong":

                        st.warning(
                            "Not quite yet. Let's work through the idea "
                            "one step at a time."
                        )

                        st.session_state.hint_level = min(
                            st.session_state.hint_level + 1, 4
                        )

                    elif status == "confused":

                        st.info(
                            "That's okay. Let's make the explanation simpler."
                        )

                        st.session_state.confused = True

                except Exception as error:

                    st.error(
                        f"Could not check your reply: {error}"
                    )


        # ---------------- TEACH-BACK ----------------

        st.divider()
        st.subheader("🧠 Teach Back")
        st.write(
            "Explain the concept in your own words. "
            "Nudge will check your understanding."
        )

        teach_back_text = st.text_area(
            "How would you explain this concept to someone else?",
            key="teach_back_input"
        )

        if st.button("Check My Understanding", key="teach_back_button"):

            if not teach_back_text.strip():
                st.warning("Please write your explanation first.")

            else:
                try:
                    with st.spinner("Reviewing your explanation..."):
                        teach_back_result = assess_teach_back(
                            question=st.session_state.question,
                            concept=result.get("concept_to_revisit", ""),
                            student_explanation=teach_back_text,
                            language=st.session_state.language
                        )

                    st.session_state.teach_back_result = teach_back_result

                except Exception as error:
                    st.error(f"Could not review your explanation: {error}")

        if st.session_state.get("teach_back_result"):
            teach_result = st.session_state.teach_back_result

            st.write("**Your understanding:**")
            st.write(teach_result["understanding_level"])

            st.write("**Feedback:**")
            st.info(teach_result["feedback"])

            st.write("**Misconception summary:**")
            st.write(teach_result["misconception_summary"])

            st.write("**Next step:**")
            st.write(teach_result["next_action"])


        # ---------------- CONFUSION HANDLING ----------------

        st.divider()
        st.subheader("Still confused?")

        confusion_message = st.text_input(
            "Tell Nudge what you are finding difficult:",
            placeholder="I don't understand why we use this sign...",
            key="confusion_input"
        )

        if st.button(
            "Explain It More Simply",
            key="simpler_explanation_button"
        ):

            if not confusion_message.strip():

                st.warning(
                    "Please tell Nudge what you are finding difficult."
                )

            else:

                confusion = handle_confusion(confusion_message)

                st.session_state.confused = True

                try:
                    with st.spinner(
                        "Preparing a simpler explanation..."
                    ):

                        explanation = explain_confusion(
                            question=st.session_state.question,
                            student_message=confusion_message,
                            language=st.session_state.language
                        )

                    st.session_state.simple_explanation = explanation
                    st.session_state.return_to_problem = False

                except Exception as error:

                    st.error(
                        f"Could not prepare the explanation: {error}"
                    )


        # ---------------- DISPLAY SIMPLER EXPLANATION ----------------

        if st.session_state.simple_explanation:

            st.divider()
            st.subheader("🌱 Let's make it simpler")

            st.info(
                st.session_state.simple_explanation["explanation"]
            )

            st.write(
                "**Now try this:** "
                + st.session_state.simple_explanation["next_action"]
            )

            if st.button(
                "↩️ Return to My Original Problem",
                key="return_to_problem_button"
            ):

                st.session_state.return_to_problem = True
                st.session_state.simple_explanation = None
                st.rerun()


        # ---------------- RETURN TO ORIGINAL STEP ----------------

        if st.session_state.return_to_problem:

            st.success(
                "You're back at your original problem. "
                "Try correcting the highlighted step."
            )

            st.write(
                f"**Return to Step {wrong_step}:** "
                "Edit your working above and click Check My Work again."
            )


# ---------------- FINAL ANSWER CHECK ----------------

if st.session_state.diagnosis and st.session_state.reference:

    st.divider()
    st.header("6. Check Your Final Answer")

    st.write(
        "Enter your final answer. Nudge will check whether "
        "it is mathematically equivalent to the correct answer."
    )

    student_final_answer = st.text_input(
        "Your final answer",
        placeholder="For example: x = 3 or x = 2",
        key="final_answer_input"
    )

    if st.button(
        "✅ Check Final Answer",
        key="check_final_answer_button"
    ):

        if not student_final_answer.strip():

            st.warning("Please enter your final answer.")

        else:

            try:
                with st.spinner("Checking your final answer..."):

                    answer_result = check_final_answer(
                        question=st.session_state.question,
                        student_answer=student_final_answer,
                        reference_answer=st.session_state.reference[
                            "final_answer"
                        ]
                    )

                st.session_state.answer_check_result = answer_result

            except Exception as error:

                st.error(
                    f"Could not check your final answer: {error}"
                )

    if st.session_state.answer_check_result:

        answer_result = st.session_state.answer_check_result

        if answer_result["is_equivalent"]:

            st.success(
                "🎉 " + answer_result["feedback"]
            )

        else:

            st.warning(
                "Not quite! " + answer_result["feedback"]
            )

