# llm_provider.py
"""Single entry point the app calls into — tries Groq first, and if it fails for
any reason (rate limit, outage, model retired, etc.) automatically falls back to
Gemini using GEMINI_API_KEY from .env. This is what protects the app from a
repeat of the "provider quietly stopped working" failure this project already
hit twice (Cerebras's llama3.1-8b and Gemini's old gemini-2.5-flash both got
retired without warning).
"""

from src import groq_caller
from src import gemini_caller
from src import reviewer as groq_reviewer


def _is_rate_limit(error: Exception) -> bool:
    text = str(error).lower()
    return "rate_limit" in text or "429" in text or "rate limit" in text


def _with_fallback(label: str, primary, fallback, *args, **kwargs):
    try:
        return primary(*args, **kwargs)
    except Exception as primary_error:
        reason = "rate limit reached" if _is_rate_limit(primary_error) else f"error: {primary_error}"
        print(f"⚠️ Groq {label} failed ({reason}). Falling back to Gemini...")
        try:
            return fallback(*args, **kwargs)
        except Exception as fallback_error:
            raise Exception(
                f"Both providers failed for {label}. "
                f"Groq: {primary_error} | Gemini: {fallback_error}"
            ) from fallback_error


def generate_tailored_resume(job_desc, feedback=""):
    return _with_fallback(
        "resume generation",
        groq_caller.generate_tailored_resume,
        gemini_caller.generate_tailored_resume,
        job_desc,
        feedback,
    )


def generate_tailored_cover_letter(tailored_resume, job_desc, feedback=""):
    return _with_fallback(
        "cover letter generation",
        groq_caller.generate_tailored_cover_letter,
        gemini_caller.generate_tailored_cover_letter,
        tailored_resume,
        job_desc,
        feedback,
    )


def review_cv(cv_data, job_description):
    return _with_fallback(
        "CV review",
        groq_reviewer.review_cv,
        gemini_caller.review_cv,
        cv_data,
        job_description,
    )


def review_cover_letter(cv_data, cover_letter_data, job_description):
    return _with_fallback(
        "cover letter review",
        groq_reviewer.review_cover_letter,
        gemini_caller.review_cover_letter,
        cv_data,
        cover_letter_data,
        job_description,
    )
