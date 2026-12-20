
import pymupdf
import faiss
import json
import numpy as np

from pathlib import Path
from sentence_transformers import SentenceTransformer


# =====================================
# 1. PROJECT PATHS
# =====================================

BASE_DIR = Path(__file__).resolve().parent

PDF_PATH = BASE_DIR / "my_information.pdf"

INDEX_PATH = BASE_DIR / "personal.index"

CHUNKS_PATH = BASE_DIR / "personal_chunks.json"


# =====================================
# 2. LOAD EMBEDDING MODEL
# =====================================

print("Loading embedding model...")

model = SentenceTransformer("all-MiniLM-L6-v2")


# =====================================
# 3. EXTRACT TEXT FROM PDF
# =====================================

def extract_text():

    if not PDF_PATH.exists():
        raise FileNotFoundError(
            f"PDF not found: {PDF_PATH}"
        )

    document = pymupdf.open(PDF_PATH)

    full_text = ""

    for page in document:

        full_text += page.get_text() + "\n"

    document.close()

    if not full_text.strip():
        raise ValueError("No readable text found in PDF.")

    return full_text


# =====================================
# 4. SPLIT TEXT INTO CHUNKS
# =====================================

def split_into_chunks(text, chunk_size=500, overlap=100):

    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunk size or overlap.")

    chunks = []

    start = 0

    while start < len(text):

        end = start + chunk_size

        chunk = text[start:end]

        if chunk.strip():
            chunks.append(chunk)

        start += chunk_size - overlap

    return chunks


# =====================================
# 5. CREATE EMBEDDINGS
# =====================================

def create_embeddings(chunks):

    embeddings = model.encode(
        chunks,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    return embeddings.astype("float32")


# =====================================
# 6. SAVE FAISS INDEX
# =====================================

def save_faiss_index(embeddings):

    dimension = embeddings.shape[1]

    index = faiss.IndexFlatIP(dimension)

    index.add(embeddings)

    faiss.write_index(
        index,
        str(INDEX_PATH)
    )

    print("FAISS index saved successfully!")


# =====================================
# 7. SAVE TEXT CHUNKS
# =====================================

def save_chunks(chunks):

    with open(
        CHUNKS_PATH,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            chunks,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("Text chunks saved successfully!")


# =====================================
# 8. LOAD SAVED CHUNKS
# =====================================

def load_chunks():

    if not CHUNKS_PATH.exists():
        raise FileNotFoundError("Chunks file not found.")

    with open(
        CHUNKS_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


# =====================================
# 9. SEARCH FAISS
# =====================================

def search_faiss(question, top_k=3):

    if not INDEX_PATH.exists():
        raise FileNotFoundError("FAISS index not found.")

    chunks = load_chunks()

    index = faiss.read_index(str(INDEX_PATH))

    if index.ntotal != len(chunks):
        raise ValueError("FAISS index and chunks do not match.")

    question_embedding = model.encode(
        [question],
        convert_to_numpy=True,
        normalize_embeddings=True
    ).astype("float32")

    actual_k = min(top_k, index.ntotal)

    scores, indices = index.search(
        question_embedding,
        actual_k
    )

    results = []

    for score, idx in zip(scores[0], indices[0]):

        if idx == -1:
            continue

        results.append({
            "chunk": chunks[idx],
            "score": float(score)
        })

    return results


# =====================================
# 10. PROCESS PDF
# =====================================

def process_pdf():

    print("\nReading PDF...")

    text = extract_text()

    print("Total characters:", len(text))

    print("\nSplitting text...")

    chunks = split_into_chunks(text)

    print("Total chunks:", len(chunks))

    print("\nCreating embeddings...")

    embeddings = create_embeddings(chunks)

    print("Embedding shape:", embeddings.shape)

    print("\nSaving FAISS index...")

    save_faiss_index(embeddings)

    print("\nSaving text chunks...")

    save_chunks(chunks)

    print("\nPDF processing completed!")


# =====================================
# 11. TEST SEARCH
# =====================================

if __name__ == "__main__":

    process_pdf()

    print("\nTesting FAISS search...")

    question = "What is my chess rating?"

    results = search_faiss(question)

    for i, result in enumerate(results):

        print(f"\nResult {i + 1}")

        print("Similarity:", result["score"])

        print("Text:", result["chunk"])

    print("\nEverything completed successfully!")
