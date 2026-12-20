
from pdf_processor import search_faiss

question = "What is my chess rating?"

results = search_faiss(question, top_k=3)

print("\nQUESTION:", question)
print("\nRETRIEVED INFORMATION:")

for i, result in enumerate(results, start=1):
    print(f"\n--- Result {i} ---")
    print("Score:", result["score"])
    print("Text:", result["chunk"])
