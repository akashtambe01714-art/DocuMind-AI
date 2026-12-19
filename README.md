# DocuMind AI

An AI-powered PDF Q&A and Auto-Quiz study assistant built with Python, Streamlit, and the Google Gemini API.

## Live Demo
[Open DocuMind AI](https://documind-ai-qpfmb9dhwvqpz3pwrefmpd.streamlit.app)

## Features
- **PDF Upload:** Upload study notes or documents (up to 200 MB).
- **Instant Q&A:** Ask questions directly based on your uploaded PDF.
- **Auto-Quiz Generator:** Automatically generates 5 multiple-choice questions (MCQs) from the document.
- **Live Score Tracking:** Tracks first-try accuracy and solved count in real time with a quiz reset option.

## Tech Stack
- **Language:** Python
- **Frontend / Deployment:** Streamlit & Streamlit Community Cloud
- **AI Model:** Google Gemini API
- **Version Control:** GitHub

## Run Locally
1. Clone the repository:
   ```bash
   git clone https://github.com/akashtambe01714-art/DocuMind-AI.git
   cd DocuMind-AI
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Add your Gemini API key in a `.env` file:
   ```env
   GEMINI_API_KEY=your_api_key_here
   ```
4. Run the app:
   ```bash
   streamlit run app.py
   ```
