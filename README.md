
# Nudge – AI Maths Tutor

Nudge is an AI-powered mathematics tutoring application that helps students understand and correct their mathematical mistakes instead of simply providing final answers.

Students can upload an image of their handwritten mathematical question and attempted solution. Nudge reads their work, identifies the first incorrect step, explains the mistake, and provides progressive hints to guide them towards the correct reasoning.

## Problem Statement

Students often struggle to identify where their mathematical reasoning goes wrong. Traditional answer-checking systems usually indicate whether an answer is right or wrong without explaining the mistake.

Nudge addresses this problem through step-by-step feedback and personalised guidance that encourages independent learning.

## Key Features

- **Image-Based Input:** Upload an image of a handwritten mathematical question and solution.
- **AI Transcription:** Extract the question and solution steps from the uploaded image.
- **First Error Detection:** Identify the first incorrect mathematical step.
- **Visual Error Highlighting:** Highlight the incorrect step.
- **Progressive Hint System:** Provide four levels of hints, from gentle guidance to more specific prompts.
- **Final Answer Checking:** Check whether a student's final answer is mathematically equivalent to the expected answer.
- **Confusion Handling:** Provide simpler explanations when students struggle to understand a concept.
- **Student Response Evaluation:** Classify student responses as fixed, partial, wrong, or confused.
- **Multilingual Support:** Generate hints and explanations in English, Hindi, and Kannada.
- **Start Over:** Allow students to restart their learning session.

## How Nudge Works

1. The student uploads an image containing a mathematical question and attempted solution.
2. AI extracts the question and individual solution steps.
3. The student can review and edit the extracted text.
4. Nudge analyses the solution and identifies the first incorrect step.
5. The incorrect step is highlighted, and the student receives an explanation.
6. Nudge provides progressive hints to encourage independent problem-solving.
7. If the student is confused, Nudge generates a simpler explanation.
8. The student can submit their final answer for checking.

**Core Principle:** Nudge guides students towards understanding rather than directly revealing the final answer.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| Streamlit | Interactive user interface |
| Groq API | AI-powered reasoning and responses |
| Vision-capable LLM | Reading uploaded mathematical solutions |
| Pillow (PIL) | Image handling |
| python-dotenv | Environment variable management |

## Project Structure

```text
nudge-ai-maths-tutor/
├── app.py
├── transcribe.py
├── diagnose.py
├── tutor.py
├── llm.py
├── prompts.py
├── requirements.txt
├── README.md
├── .env.example
└── .gitignore
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/saachi-kulkarni/nudge-ai-maths-tutor.git
cd nudge-ai-maths-tutor
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
```

### 3. Activate the virtual environment

For macOS and Linux:

```bash
source venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure the Groq API key

Create a `.env` file in the project directory.

Add your Groq API key and model configuration:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_VISION_MODEL=your_vision_model
GROQ_TEXT_MODEL=your_text_model
```

Replace the placeholders with your own valid Groq API credentials and supported model names.

### 6. Run the application

```bash
streamlit run app.py
```

The application will open in your browser.

## Learning Approach

Nudge follows a guided learning approach:

- Identify the student's first mistake.
- Explain the mathematical concept behind the mistake.
- Provide hints progressively.
- Encourage students to attempt corrections independently.
- Offer simpler explanations when needed.
- Check the student's final answer.

## Future Enhancements

- Improved mathematical answer verification.
- Text-to-speech support.
- Additional regional language support.
- Deployment for wider student access.

## Author

**Saachi Kulkarni**

Artificial Intelligence and Machine Learning

GitHub: https://github.com/saachi-kulkarni

---

*Nudge – A little guidance can make a big difference.*


## Recent Features

- PDF upload support for handwritten maths solutions.
- Multi-page PDF support with page selection.
- PDF-to-image conversion using PyMuPDF.
- Teach-Back assessment to evaluate student understanding.
- Misconception summaries and personalised next-step guidance.
