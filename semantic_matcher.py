import re
import streamlit as st

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


# Load the model only once
@st.cache_resource
def load_model():

    model = SentenceTransformer(
        "sentence-transformers/all-MiniLM-L6-v2"
    )

    return model


def split_into_sentences(text):

    sentences = re.split(
        r'[\n.!?]+',
        text
    )

    sentences = [
        sentence.strip()
        for sentence in sentences
        if len(sentence.strip().split()) >= 3
    ]

    return sentences


def semantic_match(resume_text, job_description):

    # Load pretrained model
    model = load_model()

    # Split resume and job description
    resume_sentences = split_into_sentences(
        resume_text
    )

    job_sentences = split_into_sentences(
        job_description
    )

    if not resume_sentences or not job_sentences:

        return {
            "score": 0,
            "results": []
        }

    # Convert text into embeddings
    resume_embeddings = model.encode(
        resume_sentences
    )

    job_embeddings = model.encode(
        job_sentences
    )

    # Calculate similarity
    similarity_matrix = cosine_similarity(
        job_embeddings,
        resume_embeddings
    )

    results = []

    similarities = []

    for index, job_sentence in enumerate(job_sentences):

        best_match_index = similarity_matrix[
            index
        ].argmax()

        similarity = float(
            similarity_matrix[
                index,
                best_match_index
            ]
        )

        similarities.append(similarity)

        results.append({
            "requirement": job_sentence,
            "resume_match": resume_sentences[
                best_match_index
            ],
            "similarity": round(
                similarity * 100,
                2
            ),
            "matched": similarity >= 0.45
        })

    # Overall semantic similarity
    score = (
        sum(similarities) /
        len(similarities)
    ) * 100

    return {
        "score": round(score, 2),
        "results": results
    }