from sentence_transformers import SentenceTransformer
import faiss
import numpy as np

model = SentenceTransformer("all-MiniLM-L6-v2")

bot_indexes = {}
bot_docs = {}

def create_index(bot_id, texts):
    embeddings = model.encode(texts)

    dimension = embeddings.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(np.array(embeddings))

    bot_indexes[bot_id] = index
    bot_docs[bot_id] = texts

def search(bot_id, query, k=3):
    if bot_id not in bot_indexes:
        return ["No knowledge uploaded"]

    query_vec = model.encode([query])
    distances, indices = bot_indexes[bot_id].search(np.array(query_vec), k)

    return [bot_docs[bot_id][i] for i in indices[0]]