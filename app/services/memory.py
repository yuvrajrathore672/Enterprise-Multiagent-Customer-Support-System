from pinecone import Pinecone, ServerlessSpec
from functools import lru_cache
from app.config import setting
import time
from langchain_google_genai import GoogleGenerativeAIEmbeddings
import hashlib, json, time


DIM = 3072

@lru_cache(maxsize=1)
def client():
    if not setting.pinecone_api_key:
        raise RuntimeError("Pinecone api key not found")
    return Pinecone(setting.pinecone_api_key)

def ensure_index():
    pc = client()
    if setting.pinecone_index not in pc.list_indexes().names():
        pc.create_index(
            name=setting.pinecone_index,
            dimension=DIM,
            metric='cosine',
            spec=ServerlessSpec(cloud=setting.pinecone_cloud,region=setting.pinecone_region)
        )

    for _ in range(60):
        info= pc.describe_index(setting.pinecone_index)
        if info.dimension != DIM:
            raise RuntimeError(f'Pinecone index has dim {info.dimension}; expected - {DIM}')
        if info.status.get('ready'):
            return pc.Index(setting.pinecone_index)
        time.sleep(2)
    raise RuntimeError('Pinecone index not ready within 120 sec')


@lru_cache(maxsize=2)
def index():
    ensure_index()


embeddings = GoogleGenerativeAIEmbeddings(
    model = setting.google_embedding_model,
    google_api_key= setting.google_api_key,
    output_dimensionality=DIM
)

def embedding(text):
    vector = embeddings.embed_query(text)
    if len(vector)!=DIM:
        raise RuntimeError("EMbedding missmatch")
    return vector


#to upload company policy to pinecone db
def seed_policies(docs):
    idx = index()
    for doc in docs:
        content = f"{doc['title']}\n{doc['body']}"
        idx.upsert(vectors=[{'id': str(doc['id']), 'values': embedding(content),
                             'metadata': {'text': content, 'title': doc['title']}}], namespace='company-policy')
    return {'indexed': len(docs), 'namespace': 'company-policy'}

#to retireve top4 relevant policies
def search_policies(question, top_k=4):
    result = index().query(vector=embedding(question), top_k=top_k, include_metadata=True,
                           namespace='company-policy')
    return [m.metadata['text'] for m in result.matches if m.metadata and m.metadata.get('text')]


#save customer memory
def upsert_fact(thread_id, key, value):
    """Stable vector ID overwrites old preference when updated; scoped by thread."""
    text = f'{key}: {value}'
    vector_id = hashlib.sha256(f'{thread_id}:{key}'.encode()).hexdigest()
    index().upsert(vectors=[{'id': vector_id, 'values': embedding(text),
                             'metadata': {'text': text, 'thread_id': thread_id, 'key': key}}],
                   namespace='customer-memory')


#search customer memory
def search_memories(thread_id, question, top_k=5):
    result = index().query(vector=embedding(question), top_k=top_k, include_metadata=True,
                           namespace='customer-memory', filter={'thread_id': {'$eq': thread_id}})
    return [m.metadata['text'] for m in result.matches if m.metadata and m.metadata.get('text')]

