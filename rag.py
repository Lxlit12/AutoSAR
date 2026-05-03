# AutoSAR/app/rag.py
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter  # ✅ fixed

# Load AML PDF
loader = PyPDFLoader("data/aml_laws.pdf")
documents = loader.load()

# Split into chunks for better retrieval
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,
    chunk_overlap=50
)
split_docs = text_splitter.split_documents(documents)

# Create embeddings
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

# Create vector DB
vector_db = FAISS.from_documents(split_docs, embeddings)

# Retriever
retriever = vector_db.as_retriever(search_kwargs={"k": 3})

def retrieve_law(query: str) -> str:
    docs = retriever.invoke(query)
    return "\n\n".join([doc.page_content for doc in docs])