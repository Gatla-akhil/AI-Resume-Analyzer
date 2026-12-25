import spacy
import re


# Load English NLP model
nlp = spacy.load("en_core_web_sm")


def analyze_resume(text):

    # 1. Text preprocessing
    cleaned_text = re.sub(
        r'\s+',
        ' ',
        text
    ).strip()

    # Process text using spaCy
    doc = nlp(cleaned_text)

    # 2. Extract email
    emails = re.findall(
        r'[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}',
        cleaned_text
    )

    # 3. Extract phone numbers
    phones = re.findall(
        r'(?<!\d)(?:\+?\d[\d\s().-]{8,}\d)(?!\d)',
        cleaned_text
    )

    # 4. Extract named entities
    names = []
    organizations = []
    locations = []
    dates = []

    for entity in doc.ents:

        if entity.label_ == "PERSON":
            names.append(entity.text)

        elif entity.label_ == "ORG":
            organizations.append(entity.text)

        elif entity.label_ == "GPE":
            locations.append(entity.text)

        elif entity.label_ == "DATE":
            dates.append(entity.text)

    # 5. Extract education section
    education = extract_section(
        cleaned_text,
        ["education", "academic qualifications"],
        ["experience", "projects", "skills", "certifications"]
    )

    # 6. Extract experience section
    experience = extract_section(
        cleaned_text,
        ["experience", "work experience", "employment history"],
        ["education", "projects", "skills", "certifications"]
    )

    # 7. Extract project section
    projects = extract_section(
        cleaned_text,
        ["projects", "academic projects", "personal projects"],
        ["education", "experience", "skills", "certifications"]
    )

    return {
        "emails": list(set(emails)),
        "phones": list(set(phones)),
        "names": list(set(names)),
        "organizations": list(set(organizations)),
        "locations": list(set(locations)),
        "dates": list(set(dates)),
        "education": education,
        "experience": experience,
        "projects": projects
    }


def extract_section(text, headings, next_headings):

    lower_text = text.lower()

    start = -1

    for heading in headings:

        match = re.search(
            r'(?<!\w)' + re.escape(heading) + r'(?!\w)',
            lower_text
        )

        if match:
            start = match.end()
            break

    if start == -1:
        return "Not found"

    end = len(text)

    for heading in next_headings:

        match = re.search(
            r'(?<!\w)' + re.escape(heading) + r'(?!\w)',
            lower_text[start:]
        )

        if match:
            end = min(end, start + match.start())

    return text[start:end].strip()