import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# -----------------------------------------
# 1. SKILL DATABASE
# -----------------------------------------

SKILLS = [
    "Python",
    "Java",
    "C++",
    "JavaScript",
    "HTML",
    "CSS",
    "SQL",
    "MySQL",
    "MongoDB",
    "Machine Learning",
    "Deep Learning",
    "Artificial Intelligence",
    "Natural Language Processing",
    "NLP",
    "Data Science",
    "Pandas",
    "NumPy",
    "Scikit-learn",
    "TensorFlow",
    "PyTorch",
    "Git",
    "GitHub",
    "AWS",
    "Azure",
    "Docker",
    "REST API",
    "Flask",
    "Django",
    "Streamlit",
    "React",
    "Power BI",
    "Excel"
]


# -----------------------------------------
# 2. TEXT CLEANING
# -----------------------------------------

def clean_text(text):

    text = text.lower()

    text = re.sub(
        r'[^a-z0-9+#.\s]',
        ' ',
        text
    )

    text = re.sub(
        r'\s+',
        ' ',
        text
    )

    return text.strip()


# -----------------------------------------
# 3. SKILL EXTRACTION
# -----------------------------------------

def get_skills(text):

    cleaned_text = clean_text(text)

    found_skills = []

    for skill in SKILLS:

        cleaned_skill = clean_text(skill)

        pattern = (
            r'(?<![a-z0-9])'
            + re.escape(cleaned_skill)
            + r'(?![a-z0-9])'
        )

        if re.search(pattern, cleaned_text):

            if skill not in found_skills:

                found_skills.append(skill)

    return found_skills


# -----------------------------------------
# 4. SENTENCE EXTRACTION
# -----------------------------------------

def get_sentences(text):

    sentences = re.split(
        r'(?<=[.!?])\s+|\n+',
        text
    )

    return [
        sentence.strip()
        for sentence in sentences
        if len(sentence.split()) >= 5
    ]


# -----------------------------------------
# 5. TEXT SIMILARITY
# -----------------------------------------

def calculate_similarity(resume_text, job_description):

    try:

        vectorizer = TfidfVectorizer(
            stop_words="english",
            max_features=3000
        )

        vectors = vectorizer.fit_transform([
            resume_text,
            job_description
        ])

        score = cosine_similarity(
            vectors[0:1],
            vectors[1:2]
        )[0][0]

        return round(float(score) * 100, 2)

    except ValueError:

        return 0.0


# -----------------------------------------
# 6. PROFESSIONAL SUMMARY
# -----------------------------------------

def generate_summary(resume_text, skills):

    sentences = get_sentences(resume_text)

    if not sentences:

        return "No sufficient resume text available."

    summary = " ".join(sentences[:3])

    if skills:

        summary += (
            "\n\nDetected technical skills: "
            + ", ".join(skills)
        )

    return summary


# -----------------------------------------
# 7. STRENGTH ANALYSIS
# -----------------------------------------

def analyze_strengths(skills, job_skills):

    matched = [
        skill for skill in skills
        if skill in job_skills
    ]

    if not matched:

        return [
            "No matching technical skills "
            "were identified by the skill dictionary."
        ]

    return [
        f"Resume demonstrates knowledge of {skill}."
        for skill in matched
    ]


# -----------------------------------------
# 8. SKILL GAP ANALYSIS
# -----------------------------------------

def analyze_skill_gaps(skills, job_skills):

    missing = [
        skill for skill in job_skills
        if skill not in skills
    ]

    return missing


# -----------------------------------------
# 9. EXPERIENCE ANALYSIS
# -----------------------------------------

def analyze_experience(resume_text):

    text = resume_text.lower()

    experience_keywords = [
        "internship",
        "intern",
        "developer",
        "engineer",
        "worked",
        "professional experience",
        "employment"
    ]

    found = [
        word for word in experience_keywords
        if word in text
    ]

    if found:

        return (
            "Potential work or project experience "
            "references were identified: "
            + ", ".join(found)
            + ". Please review the original resume."
        )

    return (
        "No clear work experience keywords were detected. "
        "This does not necessarily mean the candidate "
        "has no experience."
    )


# -----------------------------------------
# 10. RESUME IMPROVEMENTS
# -----------------------------------------

def generate_improvements(
    resume_text,
    skills,
    missing_skills
):

    suggestions = []

    if len(resume_text.split()) < 100:

        suggestions.append(
            "Add more relevant details about education, "
            "projects and experience."
        )

    if not skills:

        suggestions.append(
            "Include a clearly labelled technical skills section."
        )

    if missing_skills:

        suggestions.append(
            "If you genuinely possess these skills, "
            "add supporting evidence: "
            + ", ".join(missing_skills)
        )

    if "project" not in resume_text.lower():

        suggestions.append(
            "Consider including relevant academic or personal projects."
        )

    if not suggestions:

        suggestions.append(
            "Add measurable project achievements and "
            "specific technical contributions."
        )

    return suggestions


# -----------------------------------------
# 11. INTERVIEW QUESTIONS
# -----------------------------------------

def generate_questions(matched_skills):

    questions = []

    for skill in matched_skills[:5]:

        questions.append(
            f"Explain your practical experience with {skill}."
        )

    if not questions:

        questions.append(
            "Describe a technical project you have completed."
        )

    return questions


# -----------------------------------------
# 12. MAIN ANALYZER FUNCTION
# -----------------------------------------

def analyze_with_llm(resume_text, job_description):

    # Extract skills

    resume_skills = get_skills(
        resume_text
    )

    job_skills = get_skills(
        job_description
    )

    # Calculate similarity

    similarity = calculate_similarity(
        resume_text,
        job_description
    )

    # Generate summary

    summary = generate_summary(
        resume_text,
        resume_skills
    )

    # Analyze strengths

    strengths = analyze_strengths(
        resume_skills,
        job_skills
    )

    # Analyze missing skills

    missing_skills = analyze_skill_gaps(
        resume_skills,
        job_skills
    )

    # Analyze experience

    experience = analyze_experience(
        resume_text
    )

    # Generate suggestions

    improvements = generate_improvements(
        resume_text,
        resume_skills,
        missing_skills
    )

    # Generate interview questions

    questions = generate_questions(
        [
            skill for skill in resume_skills
            if skill in job_skills
        ]
    )

    # Build final report

    report = f"""
# AI RESUME ANALYSIS REPORT

## 1. Professional Summary

{summary}

## 2. Resume Similarity Score

{similarity}%

This score is based on TF-IDF text similarity,
not a validated hiring score.

## 3. Detected Resume Skills

{", ".join(resume_skills) if resume_skills else "No skills detected."}

## 4. Job Description Skills

{", ".join(job_skills) if job_skills else "No recognized skills detected."}

## 5. Candidate Strengths

"""

    for strength in strengths:

        report += f"\n- {strength}"

    report += "\n\n## 6. Skills Not Demonstrated in Resume\n"

    if missing_skills:

        for skill in missing_skills:

            report += f"\n- {skill}"

    else:

        report += "\nNo recognized skill gaps detected."

    report += f"""

## 7. Experience Analysis

{experience}

## 8. Resume Improvement Suggestions

"""

    for suggestion in improvements:

        report += f"\n- {suggestion}"

    report += "\n\n## 9. Interview Preparation Questions\n"

    for index, question in enumerate(
        questions,
        start=1
    ):

        report += f"\n{index}. {question}"

    report += """
# -----------------------------------------
# 13. RESUME GRADING SYSTEM
# -----------------------------------------

def calculate_resume_grade(similarity, matched_skills, missing_skills):

    total_skills = len(matched_skills) + len(missing_skills)

    if total_skills > 0:
        skill_score = (
            len(matched_skills) / total_skills
        ) * 100
    else:
        skill_score = 0

    final_score = (
        (similarity * 0.60) +
        (skill_score * 0.40)
    )

    if final_score >= 85:
        grade = "A"
        feedback = "Excellent match"

    elif final_score >= 70:
        grade = "B"
        feedback = "Good match"

    elif final_score >= 50:
        grade = "C"
        feedback = "Average match"

    else:
        grade = "D"
        feedback = "Needs improvement"

    return {
        "score": round(final_score, 2),
        "grade": grade,
        "feedback": feedback
    }   

## Important Note

This report is generated using lightweight
rule-based NLP and TF-IDF techniques.

It does not use a Large Language Model.
Missing evidence does not prove that a candidate
lacks a particular skill.

Please verify all findings manually.
"""

    return report