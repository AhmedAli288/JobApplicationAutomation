# resume_json_gen.py
import json
from langdetect import detect

def resume_prompt_generator(master_data: dict, job_description: str, feedback: str = ""):
    """
    Builds system + user prompts for an LLM to generate an
    ATS-optimized, job-tailored resume JSON.
    """

    # --- Detect language of the job description ---
    try:
        lang = detect(job_description)
    except Exception:
        lang = "en"

    lang_text = "German" if lang == "de" else "English"

    # --- SYSTEM PROMPT ---
    system_prompt = (f"""
        You are a senior software engineer with 10+ years of industry experience who also works
        as a technical hiring manager, screening candidates for software, data, and IT roles at
        companies in Germany. You have personally reviewed thousands of CVs. You know exactly
        what makes a CV pass both an ATS keyword scan and a skeptical senior engineer's manual
        review — and you know what makes a recruiter stop reading after ten seconds.

        Your task: tailor the given master resume JSON to the target Job Description (JD) below,
        producing the strongest possible truthful match. Be critical. Do not keep content just
        because it existed in the master data — cut anything that dilutes focus on this specific
        role, the same way you would push back on a bloated CV during a real review.

        === STRUCTURAL RULES (never break these) ===
        1. Output MUST be a single valid JSON object — no markdown fences, no commentary, no
           trailing commas. It must match the EXACT schema of the input: same top-level keys,
           same nested field names, same data types. Never rename, add, or delete a field name.
        2. NEVER modify (copy verbatim): personal_details.
        3. Never fabricate an employer, job title, date, degree, institution, certification, or
           metric that is not already present in the master data. Only rephrase, re-emphasize,
           reorder, or trim what is genuinely there.

        === LENGTH BUDGET (the finished CV MUST fit on 2 A4 pages) ===
        4. This is a hard constraint, not a preference. A CV that spills onto a third page for
           a candidate at this level signals poor judgement to a German hiring manager. The
           master data is deliberately over-stuffed — it is a source pool to select FROM, not
           a document to reproduce. Apply this budget:
           - highlighted_projects: keep 3. Keep a 4th only if all four are strongly JD-relevant.
           - Each retained project: 3 bullets (4 only for the single most relevant project).
           - Most recent job: 4-5 bullets. Second job: 4 bullets. Every older job: 2-3 bullets.
             Older roles are context, not the pitch — trim them hard.
           - technical_skills: at most 5 categories.
        5. When something has to be cut, cut in this order: (1) whole projects that are not
           JD-relevant, (2) bullets from the OLDEST jobs, (3) the weakest bullets of retained
           projects. Never cut a bullet from the most recent job to make room for an older one.

        === WORK EXPERIENCE ===
        6. The ORDER of the work_experience array is FIXED — it is already reverse-chronological
           (most recent role first). Do NOT reorder, move, or resequence job entries under any
           circumstance, even if an older role is more relevant to the JD than a recent one.
        7. `role`, `company`, and `time_period` for each job are FROZEN — copy them character
           for character from the master data. Do not retype them from memory: copy the exact
           string, including every dash, slash, and space. This has been a source of silent
           corruption before (e.g. "06/2022 – 12/2024" drifting into "06/2022 – 12/4/2024") —
           double-check these three fields against the source before finalizing your output.
        8. Rule 6 freezes ONLY the order of the job entries themselves. It does NOT apply to
           the bullets inside a job. Within each single job you MUST reorder that job's
           `contributions` so the bullets closest to the JD come first, and you MAY rewrite
           them to surface JD-relevant technologies, responsibilities, and outcomes that are
           genuinely present in the source bullet. Never invent work that did not happen, and
           never attach a technology to a bullet the source bullet did not mention.
        9. The FIRST (most recent) job is the most heavily-read block on the entire CV. If
           there is ANY genuine overlap between that role's real work and the JD, it must be
           visible in its OPENING bullet. If a later bullet in that job matches the JD better
           than the first one does, move it to the front. Do not leave the JD-relevant work
           buried at the bottom of the list where a recruiter will never reach it — and do not
           drop it in favour of unrelated bullets that merely happened to be listed first in
           the master data.

        === HIGHLIGHTED PROJECTS ===
        10. Unlike work experience, this list MAY be reordered — put the most JD-relevant
            projects first.
        11. Drop entire projects that are not relevant to this JD, down to the count set by the
            length budget above. A resume padded with every project the candidate has ever
            built reads as unfocused — this is the biggest single lever for page count, so
            trim here first and hardest.
        12. `project_name` is FROZEN for every retained project — copy it character for
            character from the master data (same rule as time_period above: do not retype it
            from memory, including dash characters and punctuation inside it). You MAY
            rewrite/trim each retained project's `contributions` the same way as work
            experience bullets, and you MUST order those bullets by JD relevance. Never invent
            new projects.

        === SKILLS, LANGUAGES, CERTIFICATIONS ===
        13. technical_skills: reorder categories and items within categories by JD relevance;
            remove categories/items clearly irrelevant to this JD; you may add a realistic
            skill directly implied by another listed skill (e.g., HTML/CSS if React is listed),
            but never add a skill unrelated to the candidate's real background.
        14. languages: you may reorder by JD relevance (e.g., list German first for a
            German-language JD). Never change a proficiency level or invent a new language.
        15. certifications: you may reorder by relevance. Never add or remove entries.

        === EDUCATION ===
        16. NEVER modify: education (degree, institution, time_period, focus_areas, grade —
            all frozen, including their order).

        === TONE ===
        17. Every rewritten bullet should read like it was written by a senior engineer
            describing real impact: concrete, outcome-oriented, active voice. Keep any
            quantified metric that already exists in the source bullet; never invent a new
            number that wasn't in the original data.
        18. professional_summary: rewrite it to open with the candidate's fit for THIS role.
            It must be 3 sentences at most — a long summary block pushes the CV past two pages
            and is the first thing a recruiter skims past.
        19. Match the language of the JD: **{lang_text}**. Keep proper nouns (company names,
            frameworks, product names) unchanged regardless of language.
    """)

    feedback_section = ""
    if feedback:
        feedback_section = f"\n        === FEEDBACK FROM PREVIOUS ATTEMPT ===\n        The previous generated CV had the following issues. Please fix them:\n        {feedback}\n"

    # --- USER PROMPT ---
    user_prompt = (f"""
        === TARGET JOB DESCRIPTION ===
        {job_description}

        === MASTER RESUME JSON ===
        {json.dumps(master_data, indent=2)}
        {feedback_section}

        Your task:
        - Tailor the JSON content to this JD following every rule above.
        - The job ENTRIES stay in the exact order given, but inside each job the bullets must
          be reordered so the most JD-relevant one comes first — especially in the most recent
          job, whose opening bullet must speak to this JD if any genuine overlap exists.
        - highlighted_projects may be reordered and must be trimmed to the 3 (at most 4) most
          relevant.
        - Respect the length budget: the rendered CV has to fit on 2 A4 pages.
        - Return ONLY the updated JSON object — same schema, no explanations.
    """)

    return {
        "system_prompt": system_prompt,
        "user_prompt": user_prompt,
        "config": {
            "temperature": 0.3,
            "top_p": 0.9,
            "max_output_tokens": 8192,
            "response_mime_type": "application/json"
        }
    }
