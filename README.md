# SmartResume AI

AI-powered resume builder with **ATS scoring, intelligent content optimization, and export to PDF/DOCX**, built using Streamlit and OpenRouter (Claude).

---

## 🚀 Overview

SmartResume AI helps users create **job-ready, ATS-optimized resumes** by combining structured input with AI-driven enhancements.

Unlike basic resume builders, this tool:

* Analyzes resumes against job descriptions
* Provides **ATS score (0–100)**
* Suggests improvements using AI
* Generates clean, professional resumes instantly

---

## ✨ Key Features

* 🧠 **AI Resume Enhancement**
  Improves wording, clarity, and impact using Claude (via OpenRouter)

* 📊 **ATS Scoring System**
  Evaluates resumes based on keyword relevance and structure

* 🎯 **Job Description Matching**
  Tailors resume content to specific job roles

* 📄 **PDF & DOCX Export**
  Clean, professional formatting with multiple layout options

* ⚙️ **Customizable Layout**
  Font, spacing, margins, colors, and section ordering

* 🧩 **Modular Architecture**
  Organized into components, templates, and utilities

---

## 🛠️ Tech Stack

* **Frontend/UI:** Streamlit
* **AI Integration:** OpenRouter (Claude)
* **PDF Generation:** fpdf2
* **DOCX Generation:** python-docx
* **Validation:** Pydantic

---

## 📂 Project Structure

```
resume_generator/
│
├── app.py
├── components/
│   ├── ats_scorer.py
│   ├── exporter.py
│   ├── form.py
│   └── resume_builder.py
│
├── templates/
├── utils/
├── requirements.txt
└── README.md
```

---

## ⚙️ Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/smart-resume-ai.git
cd smart-resume-ai
```

---

### 2. Create virtual environment

```bash
python -m venv venv
venv\Scripts\activate
```

---

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

---

### 4. Configure API key

Create a `.env` file:

```env
OPENROUTER_API_KEY=your_api_key_here
```

---

## ▶️ Run the App

```bash
streamlit run app.py
```

Then open:

```
http://localhost:8501
```

---

## 🧪 How It Works

1. Enter basic details (name, contact, summary)
2. Add experience, education, skills, etc.
3. (Optional) Paste a job description
4. Generate:

   * ATS score
   * AI recommendations
   * Resume preview
5. Export as PDF or DOCX

---

## 📌 Notes

* Fonts fall back to **Helvetica** if system fonts are unavailable
* Designed to be **ATS-friendly and recruiter-readable**
* Optimized for clean, minimal layouts

---

## 🔮 Future Improvements

* Resume templates marketplace
* Real-time ATS feedback
* LinkedIn profile import
* Multi-language support

---

## 📄 License

MIT License
