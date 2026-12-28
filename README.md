# AI Learning Companion for Students

## InfiLearn: Learn Smarter. Grow Faster.
 
**Live Demo:** PASTE-YOUR-LIVE-LINK-HERE

## Project Overview
AI Learning Companion for Students is an AI-powered educational solution designed to make learning more interactive, personalized, and accessible. It aims to assist students in understanding academic concepts, resolving doubts, and improving their overall learning experience through intelligent assistance.

## Project Objective
The main objective of this project is to develop an AI-based learning companion that supports students in their academic journey. It aims to:

- Provide personalized learning assistance.
- Help students understand difficult concepts.
- Offer quick responses to academic queries.
- Make learning more interactive and engaging.
- Support independent and self-paced learning.

## Features
- **AI Tutor:** Ask doubts and get complete, simple explanations (LLM)
- **Notes-based answers:** Ask questions from your own notes and view the source (basic RAG)
- **Quiz Arena:** Take quizzes with difficulty levels, scores and explanations
- **Study suggestions:** See weak topics and practise them (rule-based recommendation)
- **Study tools:** Focus timer, flashcards, study planner and notes summary
- **Progress dashboard:** Track quiz scores, activity and streaks
- **Interface:** Light and dark mode, and copy answer

## Technologies Used
- Python
- Streamlit
- Google Gemini API
- pypdf

## How to Run
1. Install the requirements:
   `pip install -r requirements.txt`
2. Add your `GEMINI_API_KEY` to `.streamlit/secrets.toml`
3. Start the app:
   `python -m streamlit run app.py`

## Limitations
- AI answers can be wrong.
- Notes search matches words only.
- Progress is lost on refresh unless it is downloaded first.

## Conclusion
The AI Learning Companion for Students aims to enhance the educational experience by integrating artificial intelligence into the learning process. Through personalized guidance and intelligent academic support, the project seeks to make education more effective, accessible, and student-friendly.


