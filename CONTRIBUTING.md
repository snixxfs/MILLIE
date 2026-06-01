# Contributing to MILLIE

First off, thank you for considering contributing to **MILLIE**! It people like you who make open source such an incredible community.

---

## 🛠️ Local Environment Setup

1. Fork and clone the repository:
   ```bash
   git clone https://github.com/your-username/millie.git
   cd millie
   ```
2. Create a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install backend dependencies and developer tools:
   ```bash
   pip install -r server/requirements.txt
   ```
4. Start the development server:
   ```bash
   python server/init_db.py
   cd server
   uvicorn app:app --reload
   ```

---

## 📝 Coding Standards

To maintain code readability and reliability, please adhere to:
- **Python**: Follow **PEP 8** formatting guidelines. Use descriptive variable names and provide docstrings for new functions.
- **Frontend**: Use clean vanilla CSS properties matching the MILLIE design system. Avoid ad-hoc utility classes. Keep javascript scripts highly modular.
- **Security**: Never commit secrets, API keys, database files, or file uploads to Git. Always verify `.gitignore` matches before pushing.

---

## 🚀 Pull Request Checklist

When submitting a Pull Request, ensure that:
1. Your code builds successfully and passes local testing.
2. New features are thoroughly tested (e.g. check OCR and search returns).
3. Documentation is updated if API endpoints or architectures change.
4. Your commits are clean, descriptive, and reference active issues.
