import os
import re
from functools import lru_cache

from app.matching import SKILLS


class ModelUnavailable(RuntimeError):
    pass


@lru_cache(maxsize=1)
def encoder():
    model_path = os.getenv("SENTENCE_MODEL_PATH")
    if not model_path or not os.path.isdir(model_path):
        raise ModelUnavailable("Configure an installed 384-dimensional sentence-transformer model")
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise ModelUnavailable("Install the optional NLP requirements") from exc
    model = SentenceTransformer(model_path, device="cpu", local_files_only=True, trust_remote_code=False)
    if model.get_sentence_embedding_dimension() != 384:
        raise ModelUnavailable("The configured model must use 384-dimensional embeddings")
    return model


def embed(texts: list[str]) -> list[list[float]]:
    return encoder().encode(texts, normalize_embeddings=True, show_progress_bar=False).tolist()


def extract_resume(text: str) -> dict:
    try:
        tokenizer = spacy_tokenizer()
    except ImportError:
        words = text
    else:
        words = " ".join(token.text for token in tokenizer(text))
    skills = [
        name for name in SKILLS
        if re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", words, re.I)
    ]
    headings = [
        line.strip().strip(":") for line in text.splitlines()
        if line.strip().strip(":").casefold() in {"education", "projects", "experience", "skills", "certifications", "summary"}
    ]
    return {"skills": skills, "headings": list(dict.fromkeys(headings))}


@lru_cache(maxsize=1)
def spacy_tokenizer():
    import spacy

    return spacy.blank("en")
