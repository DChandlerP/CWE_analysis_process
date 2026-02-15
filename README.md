# SAST Policy Triage Generator

This project is an experiment in using Google's Gemini API to automate the creation of triage documentation for Static Application Security Testing (SAST) findings.

## Project Overview

The goal was to take a list of SAST policies (exported as `cycode_policies.csv`) and use an LLM to generate a structured "Triage Guide" for each one. The guide includes:
- **Vulnerability 101:** What the issue is.
- **Context Evaluation:** How to determine if it's a false positive based on file location (Test vs. Production).
- **Triage Steps:** Logical verification steps.
- **Remediation:** Standard fixes.

## Key Features & Learnings

- **Gemini 3.0 Pro:** Initially used Gemini 2.0 Flash, but upgraded to **Gemini 3.0 Pro** for better reasoning capabilities on code analysis.
- **Robust Rate Limiting:** The initial implementation hit the API's rate limits immediately. I integrated the `tenacity` library to handle `429 Too Many Requests` errors with **exponential backoff**.
- **Performance:** While the script runs slower due to the necessary pauses and retries (respecting the free tier limits), it is now reliable and doesn't crash.
- **Conclusion:** This experiment proved that automating documentation for a large, organized list of technical topics is a viable use case for LLMs, saving significant manual effort.

## Prerequisites

- **Python 3.8+**
- A **Google Gemini API Key**

## Setup & Usage

### 1. Create a Virtual Environment

It is recommended to use a virtual environment to manage dependencies.

```bash
# macOS/Linux
python3 -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

### 2. Install Requirements

Install the necessary Python packages, including `google-genai` and `tenacity`.

```bash
pip install -r requirements.txt
```

### 3. Configure API Key

Create a `.env` file in the project root and add your Gemini API key:

```env
API_KEY=your_actual_api_key_here
```

### 4. Verify Model Access (Optional)

Run the helper script to confirm your API key has access to Gemini 3.0 models:

```bash
python verify_models.py
```

### 5. Run the Generator

Run the main script to process the CSV and generate markdown files:

```bash
python gemini.py
```

The script will:
1. Read `cycode_policies.csv`.
2. Generate a `README_[PolicyName].md` for each row.
3. Automatically pause or retry if rate limits are hit.
