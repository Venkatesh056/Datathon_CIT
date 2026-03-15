from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings

embedding_model = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)


def load_vector_db(path="policy_vectordb"):

    return FAISS.load_local(
        path,
        embedding_model,
        allow_dangerous_deserialization=True
    )


def retrieve_policy(query, vector_db):

    retriever = vector_db.as_retriever(search_kwargs={"k":3})

    docs = retriever.invoke(query)

    context = "\n".join([d.page_content for d in docs])

    return context