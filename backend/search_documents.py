import os

from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from supabase import create_client
from langsmith import traceable

from policy_resolver import resolve_policy


# ============================================================
# CONFIG
# ============================================================

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

EMBEDDING_MODEL_NAME = (
    "sentence-transformers/all-MiniLM-L6-v2"
)

EMBEDDING_DIMENSIONS = 384

DEFAULT_LIMIT = 5


# ============================================================
# VALIDATE ENVIRONMENT
# ============================================================

if not SUPABASE_URL:
    raise ValueError(
        "SUPABASE_URL is missing from .env"
    )

if not SUPABASE_KEY:
    raise ValueError(
        "SUPABASE_KEY is missing from .env"
    )


# ============================================================
# CLIENTS
# ============================================================

supabase = create_client(
    SUPABASE_URL,
    SUPABASE_KEY
)


print("Loading embedding model...")

embedding_model = SentenceTransformer(
    EMBEDDING_MODEL_NAME
)

print("Embedding model loaded.")


# ============================================================
# CREATE QUERY EMBEDDING
# ============================================================

def create_query_embedding(query):
    """
    Convert the user's question into a 384-dimensional
    embedding using the same model used during ingestion.
    """

    embedding = embedding_model.encode(
        query,
        normalize_embeddings=True
    )

    embedding = embedding.tolist()

    if len(embedding) != EMBEDDING_DIMENSIONS:
        raise ValueError(
            f"Expected {EMBEDDING_DIMENSIONS} dimensions, "
            f"but received {len(embedding)}"
        )

    return embedding


# ============================================================
# SEARCH DOCUMENTS
# ============================================================

@traceable(
    name="Search Policy Documents",
    run_type="retriever"
)
def search_documents(
    query,
    authenticated_user_id,
    limit=DEFAULT_LIMIT
):
    """
    Search authorized policy documents and resolve
    which policy applies.

    Flow:

        authenticated_user_id
                ↓
        match_policy_documents RPC
                ↓
        retrieved documents
                ↓
        resolve_policy()
                ↓
        resolved policy
                ↓
        return result
    """

    # --------------------------------------------------------
    # Validate query
    # --------------------------------------------------------

    if not query or not query.strip():
        raise ValueError(
            "Query cannot be empty."
        )


    # --------------------------------------------------------
    # Validate authenticated user
    # --------------------------------------------------------

    if not authenticated_user_id:
        raise ValueError(
            "authenticated_user_id is required."
        )


    # --------------------------------------------------------
    # Create query embedding
    # --------------------------------------------------------

    query_embedding = create_query_embedding(
        query
    )


    # --------------------------------------------------------
    # Retrieve authorized documents
    # --------------------------------------------------------

    response = supabase.rpc(
        "match_policy_documents",
        {
            "query_embedding": query_embedding,

            "authenticated_user_id":
                authenticated_user_id,

            "match_count": limit
        }
    ).execute()


    retrieved_documents = (
        response.data or []
    )


    # --------------------------------------------------------
    # No documents retrieved
    # --------------------------------------------------------

    if not retrieved_documents:

        return {
            "success": False,

            "retrieved_documents": [],

            "policy_resolution": {
                "decision": (
                    "INSUFFICIENT_EVIDENCE"
                ),

                "applicable_rule": "",

                "source_document": "",

                "override_applied": False,

                "reason": (
                    "No authorized policy documents "
                    "were retrieved."
                ),

                "confidence": "LOW"
            }
        }


    # --------------------------------------------------------
    # Resolve policy
    # --------------------------------------------------------

    policy_resolution = resolve_policy(
        question=query,
        retrieved_documents=retrieved_documents
    )


    # --------------------------------------------------------
    # Return result
    # --------------------------------------------------------

    return {
        "success": True,

        "retrieved_documents": (
            retrieved_documents
        ),

        "policy_resolution": (
            policy_resolution
        )
    }


# ============================================================
# DISPLAY RESULTS
# ============================================================

def print_results(result):

    if not result:
        print()
        print(
            "No policy search result."
        )
        return


    # ========================================================
    # POLICY RESOLUTION
    # ========================================================

    policy_resolution = (
        result.get(
            "policy_resolution"
        )
    )


    if policy_resolution:

        print()
        print("=" * 70)
        print("POLICY RESOLUTION")
        print("=" * 70)

        print()

        print(
            f"Decision: "
            f"{policy_resolution.get('decision')}"
        )

        print()

        print(
            "Applicable Rule:"
        )

        print(
            policy_resolution.get(
                "applicable_rule"
            )
        )

        print()

        print(
            f"Source Document: "
            f"{policy_resolution.get('source_document')}"
        )

        print()

        print(
            f"Override Applied: "
            f"{policy_resolution.get('override_applied')}"
        )

        print()

        print(
            "Reason:"
        )

        print(
            policy_resolution.get(
                "reason"
            )
        )

        print()

        print(
            f"Confidence: "
            f"{policy_resolution.get('confidence')}"
        )


    # ========================================================
    # RETRIEVED DOCUMENTS
    # ========================================================

    retrieved_documents = (
        result.get(
            "retrieved_documents",
            []
        )
    )


    if not retrieved_documents:

        print()

        print(
            "No authorized matching documents found."
        )

        return


    print()

    print("=" * 70)

    print(
        f"Found "
        f"{len(retrieved_documents)} "
        f"retrieved results"
    )

    print("=" * 70)


    for index, document in enumerate(
        retrieved_documents,
        start=1
    ):

        print()

        print(
            f"RESULT {index}"
        )

        print(
            "-" * 70
        )

        print(
            f"Document: "
            f"{document.get('document_name')}"
        )

        print(
            f"Scope: "
            f"{document.get('scope')}"
        )

        print(
            f"Document Type: "
            f"{document.get('document_type')}"
        )

        print(
            f"Account ID: "
            f"{document.get('account_id')}"
        )

        print(
            f"Status: "
            f"{document.get('status')}"
        )

        print(
            f"Term Start: "
            f"{document.get('term_start')}"
        )

        print(
            f"Term End: "
            f"{document.get('term_end')}"
        )

        print(
            f"Effective From: "
            f"{document.get('effective_from')}"
        )

        print(
            f"Updated At: "
            f"{document.get('updated_at')}"
        )

        print(
            f"Authority: "
            f"{document.get('authority')}"
        )

        print(
            f"Similarity: "
            f"{document.get('similarity')}"
        )

        print()

        print(
            "CONTENT:"
        )

        print(
            document.get("content")
        )


# ============================================================
# CLI TEST
# ============================================================

def main():

    print()

    print("=" * 70)

    print(
        "AUTHORIZED POLICY DOCUMENT SEARCH"
    )

    print("=" * 70)


    authenticated_user_id = input(
        "\nEnter authenticated user ID: "
    ).strip()


    query = input(
        "Enter your question: "
    ).strip()


    result = search_documents(
        query=query,

        authenticated_user_id=(
            authenticated_user_id
        ),

        limit=5
    )


    print_results(
        result
    )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    main()