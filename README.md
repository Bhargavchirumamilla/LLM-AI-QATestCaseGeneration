# REST Assured Test Case Generator (Django + Docker)

This project is a web application that generates REST Assured code, TestNG assertions, and plain English test cases from either a cURL command or a Swagger/OpenAPI URL. It is built with Django, features a modern UI, and is fully containerized for easy deployment.

---

## Features

- **Input:** Accepts cURL commands or Swagger/OpenAPI URLs.
- **Test Case Generation:**
  - REST Assured Java code
  - TestNG assertions
  - Plain English test cases
- **Test Types:**
  - Positive, Negative, and Edge Cases (selectable via checkboxes)
- **UI:**
  - Responsive, modern, multi-column layout (Tailwind CSS)
  - Copy-to-clipboard buttons for all outputs
  - Scrollable, user-friendly code/result boxes
- **Dockerized:**
  - Static files served via WhiteNoise

---

## Quick Start

### 1. Clone the Repository

```sh
git clone https://github.com/Bhargavchirumamilla/LLM-AI-QATestCaseGeneration

cd LLM-AI-QATestCaseGeneration


```

### 2. Build and Run with Docker Compose (Execute Step 3 If you dont have Docker)

```sh
docker-compose up
```

- The app will be available at: [http://localhost:8000/generate/](http://localhost:8000/generate/)

### 3. Run Directly with Python (No Docker)

If you do not have Docker, you can run the app directly with Python:

1. **Create a virtual environment (recommended):**
   ```sh
   python3 -m venv venv
   source venv/bin/activate
   ```
2. **Install dependencies:**
   ```sh
   pip3 install -r requirements.txt
   ```
3. **Set up static files:**
   ```sh
   python3 manage.py collectstatic --noinput
   ```
4. **Run migrations (if needed):**
   ```sh
   python3 manage.py migrate
   ```
5. **Run the development server:**
   ```sh
   python3 manage.py runserver
   ```
6. Open your browser at: [http://localhost:8000/generate/](http://localhost:8000/generate/)

---

## LLM API Credentials (Required for Test Case Generation)

To generate test cases, you must provide your LLM (Large Language Model) API credentials. Supported providers include:
- **OpenAI** (e.g., GPT-3, GPT-4)
- **Anthropic Claude**
- **HuggingFace Inference API**

### Where to Add Your API Keys
1. **Open the file:** `generator/views.py`
2. **Find the section** Navigate to *generate_assertions_with_llm* Method where the LLM API is called (look for comments or variables like `OPENAI_API_KEY`, `CLAUDE_API_KEY`, or `HUGGINGFACE_API_KEY`).

 ```
    ##def generate_assertions_with_llm(self, response_body):
        """Generates assertions using the LLM API."""
        url = "PUT LLM API URL HERE"
        token = "PUT THE TOKEN HERE"
 ```

3. **Add your API key** as an environment variable or directly in the code (for local testing only; environment variables are recommended for production).

#### Example (Environment Variable):
```python
import os
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
```
Set the variable in your shell before running:
```sh
export OPENAI_API_KEY=sk-...your-key...
```

#### Example (Direct in Code, not recommended for production):
```python
OPENAI_API_KEY = 'sk-...your-key...'
```

#### Supported APIs
- **OpenAI:** https://platform.openai.com/account/api-keys
- **Anthropic Claude:** https://console.anthropic.com/account/keys
- **HuggingFace:** https://huggingface.co/settings/tokens

---

## Project Structure

```
bhargav-ai-main
├── Dockerfile
├── docker-compose.yml
├── manage.py
├── requirements.txt
├── generator/
│   ├── static/
│   │   ├── css/styles.css
│   │   └── js/scripts.js
│   ├── templates/generator/generate_code.html
│   ├── views.py
│   └── ...
├── test_script_generator/
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── ...
└── ...
```

---

## Development & Customization

- **Static Files:** Place your CSS/JS in `generator/static/`.
- **Templates:** Main UI is in `generator/templates/generator/generate_code.html`.
- **Backend Logic:** Main logic is in `generator/views.py`.
- **Settings:** All production and static file settings are in `test_script_generator/settings.py`.

---

## Cleaning Up & Best Practices

- Unnecessary files (e.g., `__pycache__`, `staticfiles/`, duplicate static files) are excluded via `.gitignore`.
- Only essential project files are copied in the Docker build for smaller images and faster builds.

---

## Troubleshooting

- If static files (CSS/JS) do not load, ensure you:
  - Place them in `generator/static/`
  - Run `docker-compose run web python manage.py collectstatic --noinput`
  - Rebuild the Docker image if you change static files
- If you see errors about missing modules, check that `DJANGO_SETTINGS_MODULE` is set to `test_script_generator.settings` (handled in `docker-compose.yml`).

---

## Contributing

1. Clone this repository
2. Create a new branch: `git checkout -b feature/your-feature`
3. Make your changes
4. Commit and push: `git push origin feature/your-feature`
5. Open a pull request

