# gemini_caller.py
import os
import json
import time
import typing
from typing import Dict, Any
from dotenv import load_dotenv
from google import genai
from google.genai import types

from src.resume_json_gen import resume_prompt_generator
from src.cover_letter_json_gen import cover_letter_prompt_generator

# Load key
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("❌ GEMINI_API_KEY missing! Please add it to your .env file.")

client = genai.Client(api_key=API_KEY)

# "-latest" alias so this doesn't silently rot when Google renames dated model IDs
# (this project has already hit that exact failure once with Cerebras's llama3.1-8b
# and once with the old gemini-2.5-flash — both vanished from their providers' catalogs).
MODEL_NAME = "gemini-flash-latest"


def call_gemini_with_retry(system_prompt: str, user_prompt: str, configurations: Dict[str, Any], max_retries: int = 3) -> typing.Optional[typing.Dict[str, typing.Any]]:

    config = types.GenerateContentConfig(
        system_instruction=system_prompt,
        temperature=configurations.get("temperature", 0.3),
        top_p=configurations.get("top_p", 0.9),
        max_output_tokens=configurations.get("max_output_tokens", 8192),
        response_mime_type=configurations.get("response_mime_type", "application/json"),
    )

    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=user_prompt,
                config=config,
            )
            response_text = response.text

            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0].strip()

            return json.loads(response_text)

        except Exception as e:
            print(f"⚠️ Gemini error (attempt {attempt+1}/{max_retries}): {e}")

            if attempt < max_retries - 1:
                wait_time = (2 ** attempt) + 1
                print(f"Retrying in {wait_time}s...")
                time.sleep(wait_time)
            else:
                print("❌ Final failure after maximum retries.")
                return None


def generate_tailored_resume(job_desc, feedback=""):
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ASSETS_DIR = os.path.join(BASE_DIR, "assets")

    with open(os.path.join(ASSETS_DIR, "resume.json"), "r", encoding="utf-8") as f:
        base_resume = json.load(f)

    resume_payload = resume_prompt_generator(base_resume, job_desc, feedback)

    tailored_resume = call_gemini_with_retry(
        resume_payload["system_prompt"],
        resume_payload["user_prompt"],
        resume_payload["config"],
    )

    if not tailored_resume:
        raise Exception("Failed to generate tailored resume (Gemini).")

    return tailored_resume


def generate_tailored_cover_letter(tailored_resume, job_desc, feedback=""):
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ASSETS_DIR = os.path.join(BASE_DIR, "assets")

    with open(os.path.join(ASSETS_DIR, "cover_letter.json"), "r", encoding="utf-8") as f:
        base_cover_letter = json.load(f)

    cover_payload = cover_letter_prompt_generator(
        tailored_resume,
        job_desc,
        base_cover_letter,
        feedback,
    )

    tailored_cover_letter = call_gemini_with_retry(
        cover_payload["system_prompt"],
        cover_payload["user_prompt"],
        cover_payload["config"],
    )

    if not tailored_cover_letter:
        raise Exception("Failed to generate tailored cover letter (Gemini).")

    return tailored_cover_letter


# ---------------------------
# REVIEW FUNCTIONS
# (mirrors src/reviewer.py so the fallback covers the review step too)
# ---------------------------

_REVIEW_CV_SYSTEM = """
You are a Senior Technical Recruiter. Your task is to review a CV (provided in JSON)
against a Job Description.

CRITERIA:
1. Does the CV use quantifiable results (numbers, %)?
2. Does it match the key skills in the Job Description?
3. Is the tone professional and action-oriented?

OUTPUT RULES:
- If the CV is great, start your response with [APPROVED].
- If it needs changes, start with [REVISE] and list bullet points of EXACTLY what to fix.
"""

_REVIEW_COVER_LETTER_SYSTEM = """
You are a Senior Technical Recruiter. Your task is to review a Cover Letter (provided in JSON)
against a Job Description and the candidate's CV.

CRITERIA:
1. Does the cover letter match the key skills in the Job Description and CV?
2. Is the tone professional, action-oriented, and confident?
3. Is the cover letter tailored specifically to the company and role, not generic?

OUTPUT RULES:
- If the Cover Letter is great, start your response with [APPROVED].
- If it needs changes, start with [REVISE] and list bullet points of EXACTLY what to fix in the Cover Letter.
"""


def review_cv(cv_data, job_description):
    cv_json = json.dumps(cv_data, indent=2) if isinstance(cv_data, dict) else str(cv_data)
    user_message = f"JOB DESCRIPTION:\n{job_description}\n\nCV JSON:\n{cv_json}"

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=user_message,
        config=types.GenerateContentConfig(system_instruction=_REVIEW_CV_SYSTEM),
    )
    return response.text


def review_cover_letter(cv_data, cover_letter_data, job_description):
    cv_json = json.dumps(cv_data, indent=2) if isinstance(cv_data, dict) else str(cv_data)
    cl_json = json.dumps(cover_letter_data, indent=2) if isinstance(cover_letter_data, dict) else str(cover_letter_data)
    user_message = f"JOB DESCRIPTION:\n{job_description}\n\nCV JSON:\n{cv_json}\n\nCOVER LETTER JSON:\n{cl_json}"

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=user_message,
        config=types.GenerateContentConfig(system_instruction=_REVIEW_COVER_LETTER_SYSTEM),
    )
    return response.text
