from skill_extractor import extract_skills


def match_resume(resume_text, job_description):

    resume_skills = extract_skills(resume_text)

    required_skills = extract_skills(job_description)

    matched_skills = []

    missing_skills = []

    for skill in required_skills:

        if skill in resume_skills:
            matched_skills.append(skill)

        else:
            missing_skills.append(skill)

    if len(required_skills) > 0:

        score = (
            len(matched_skills) /
            len(required_skills)
        ) * 100

    else:
        score = 0

    return {
        "score": round(score, 2),
        "resume_skills": resume_skills,
        "required_skills": required_skills,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills
    }