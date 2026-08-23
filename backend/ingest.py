import os
import re
import hashlib
from pathlib import Path
from datetime import datetime

import fitz  # PyMuPDF
import requests

from dotenv import load_dotenv
from supabase import create_client


# ============================================================
# CONFIG
# ============================================================

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")

DATA_DIRECTORY = Path("data")
GLOBAL_DIRECTORY = DATA_DIRECTORY / "global"
ACCOUNT_DIRECTORY = DATA_DIRECTORY / "accounts"


# ============================================================
# NVIDIA EMBEDDING CONFIG
# ============================================================

EMBEDDING_MODEL_NAME = "nvidia/nemotron-3-embed-1b"

EMBEDDING_DIMENSIONS = 2048

NVIDIA_EMBEDDING_URL = (
    "https://integrate.api.nvidia.com/v1/embeddings"
)


# ============================================================
# CHUNKING
# ============================================================

CHUNK_SIZE = 1500
CHUNK_OVERLAP = 250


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

if not NVIDIA_API_KEY:
    raise ValueError(
        "NVIDIA_API_KEY is missing from .env"
    )


# ============================================================
# CLIENTS
# ============================================================

supabase = create_client(
    SUPABASE_URL,
    SUPABASE_KEY
)


# ============================================================
# NVIDIA HEADERS
# ============================================================

NVIDIA_HEADERS = {
    "Authorization": f"Bearer {NVIDIA_API_KEY}",
    "Content-Type": "application/json"
}


# ============================================================
# PDF EXTRACTION
# ============================================================

def extract_text_from_pdf(pdf_path):
    """
    Extract text from every page of a PDF.
    """

    document = fitz.open(pdf_path)

    pages = []

    for page_number, page in enumerate(document):

        text = page.get_text()

        if text.strip():

            pages.append({
                "page": page_number + 1,
                "text": text.strip()
            })

    document.close()

    return pages


# ============================================================
# DOCUMENT TYPE
# ============================================================

def identify_document_type(full_text, scope):
    """
    Determine the document type.

    Scope comes from the directory, not the filename/content.
    """

    # --------------------------------------------------------
    # Account-specific PDFs
    # --------------------------------------------------------

    if scope == "account":

        return "agreement"


    # --------------------------------------------------------
    # Global support policy
    # --------------------------------------------------------

    if re.search(
        r"\bSupport\s+Policy\b",
        full_text,
        re.IGNORECASE
    ):

        return "support_policy"


    # --------------------------------------------------------
    # Global cancellation / service credit
    # --------------------------------------------------------

    if (
        re.search(
            r"\bCancellation\b",
            full_text,
            re.IGNORECASE
        )

        or

        re.search(
            r"\bService\s+Credit\b",
            full_text,
            re.IGNORECASE
        )
    ):

        return "cancellation_service_credit"


    # --------------------------------------------------------
    # Global operations / known issues
    # --------------------------------------------------------

    if (
        re.search(
            r"\bOperations\b",
            full_text,
            re.IGNORECASE
        )

        or

        re.search(
            r"\bKnown\s+Issues\b",
            full_text,
            re.IGNORECASE
        )
    ):

        return "operations"


    raise ValueError(
        "Could not identify global document type"
    )


# ============================================================
# ACCOUNT ID
# ============================================================

def get_account_id_from_filename(pdf_path, scope):
    """
    For account-specific PDFs, the filename is the account_id.

    Example:

        data/accounts/
            550e8400-e29b-41d4-a716-446655440000.pdf

    becomes:

        account_id =
        550e8400-e29b-41d4-a716-446655440000
    """

    if scope != "account":

        return None


    account_id = pdf_path.stem.strip()


    if not account_id:

        raise ValueError(
            f"Could not determine account_id from "
            f"{pdf_path.name}"
        )


    return account_id


# ============================================================
# ACCOUNT VALIDATION
# ============================================================

def validate_account_id(account_id):
    """
    Verify that the account_id exists in Supabase.
    """

    response = (
        supabase
        .table("accounts")
        .select("account_id")
        .eq(
            "account_id",
            account_id
        )
        .execute()
    )


    if not response.data:

        raise ValueError(
            f"Account ID does not exist in "
            f"public.accounts: {account_id}"
        )


    return account_id


# ============================================================
# DATE PARSING
# ============================================================

MONTHS = {

    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12

}


def parse_date(day, month, year):
    """
    Convert:

        1 January 2026

    into:

        2026-01-01
    """

    month_number = MONTHS[
        month.lower()
    ]

    return datetime(
        int(year),
        month_number,
        int(day)
    ).date().isoformat()


# ============================================================
# ACCOUNT AGREEMENT TERM
# ============================================================

def extract_term(full_text):
    """
    Extract company agreement term.

    Supports:

        Term: 1 January 2026 to 31 December 2026

        Term: 1 January 2026 - 31 December 2026

        Term: 1 January 2026 – 31 December 2026
    """

    pattern = (

        r"\bTerm\s*:\s*"

        r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})"

        r"\s*(?:to|-|–|—)\s*"

        r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})"

    )


    match = re.search(
        pattern,
        full_text,
        re.IGNORECASE | re.DOTALL
    )


    if not match:

        return None, None


    start_date = parse_date(
        match.group(1),
        match.group(2),
        match.group(3)
    )


    end_date = parse_date(
        match.group(4),
        match.group(5),
        match.group(6)
    )


    return start_date, end_date


# ============================================================
# GLOBAL POLICY EFFECTIVE DATE
# ============================================================

def extract_effective_date(full_text):
    """
    Extract global policy effective date.

    Expected format:

        Effective: 1 May 2026
    """

    pattern = (

        r"\bEffective\s*:\s*"

        r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})"

    )


    match = re.search(
        pattern,
        full_text,
        re.IGNORECASE
    )


    if not match:

        return None


    return parse_date(
        match.group(1),
        match.group(2),
        match.group(3)
    )


# ============================================================
# GLOBAL OPERATIONS UPDATED DATE
# ============================================================

def extract_updated_date(full_text):
    """
    Extract the updated date from documents such as
    the Operations Guide.

    Expected format:

        Updated: 1 May 2026
    """

    pattern = (

        r"\bUpdated\s*:\s*"

        r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})"

    )


    match = re.search(
        pattern,
        full_text,
        re.IGNORECASE
    )


    if not match:

        return None


    return parse_date(
        match.group(1),
        match.group(2),
        match.group(3)
    )


# ============================================================
# STATUS
# ============================================================

def extract_status(full_text):
    """
    Extract document status.

    Possible values:

        CURRENT
        DEPRECATED
        ACTIVE
    """

    text = full_text.upper()


    # --------------------------------------------------------
    # Check DEPRECATED first
    # --------------------------------------------------------

    if re.search(
        r"\bDEPRECATED\b",
        text
    ):

        return "DEPRECATED"


    if re.search(
        r"\bCURRENT\b",
        text
    ):

        return "CURRENT"


    if re.search(
        r"\bACTIVE\b",
        text
    ):

        return "ACTIVE"


    return None


# ============================================================
# CHUNKING
# ============================================================

def chunk_text(text):
    """
    Split text into overlapping chunks.
    """

    chunks = []

    start = 0


    while start < len(text):

        end = (
            start + CHUNK_SIZE
        )

        chunk = text[
            start:end
        ].strip()


        if chunk:

            chunks.append(
                chunk
            )


        start += (
            CHUNK_SIZE
            - CHUNK_OVERLAP
        )


    return chunks


# ============================================================
# NVIDIA EMBEDDING
# ============================================================

def create_embedding(text):
    """
    Create a 2048-dimensional embedding using
    NVIDIA nemotron-3-embed-1b.

    This is a document embedding, so the model
    receives input_type='passage'.
    """

    if not text or not text.strip():

        raise ValueError(
            "Cannot create an embedding "
            "for empty text."
        )


    payload = {

        "model":
            EMBEDDING_MODEL_NAME,

        "input":
            text,

        "input_type":
            "passage"

    }


    response = requests.post(

        NVIDIA_EMBEDDING_URL,

        headers=NVIDIA_HEADERS,

        json=payload,

        timeout=120
    )


    # --------------------------------------------------------
    # Check HTTP status
    # --------------------------------------------------------

    if response.status_code != 200:

        raise RuntimeError(

            "NVIDIA embedding API failed.\n"

            f"Status code: "
            f"{response.status_code}\n"

            f"Response: "
            f"{response.text}"

        )


    data = response.json()


    # --------------------------------------------------------
    # Validate response structure
    # --------------------------------------------------------

    if "data" not in data:

        raise RuntimeError(

            "NVIDIA embedding response "
            "does not contain 'data'.\n"

            f"Response: {data}"

        )


    if not data["data"]:

        raise RuntimeError(
            "NVIDIA returned no embeddings."
        )


    embedding = data[
        "data"
    ][0][
        "embedding"
    ]


    # --------------------------------------------------------
    # Validate dimensions
    # --------------------------------------------------------

    if len(embedding) != EMBEDDING_DIMENSIONS:

        raise ValueError(

            f"Expected "
            f"{EMBEDDING_DIMENSIONS} dimensions, "

            f"but received "
            f"{len(embedding)}"

        )


    return embedding


# ============================================================
# DOCUMENT ID
# ============================================================

def create_document_id(pdf_path):
    """
    Create a stable document ID based on the relative path.
    """

    relative_path = pdf_path.relative_to(
        DATA_DIRECTORY
    )


    path_string = str(
        relative_path
    ).lower().strip()


    return hashlib.sha256(
        path_string.encode("utf-8")
    ).hexdigest()


# ============================================================
# DELETE EXISTING DOCUMENT
# ============================================================

def delete_existing_document(document_id):
    """
    Remove existing chunks for this document.

    This makes ingestion idempotent.
    """

    (
        supabase
        .table("policy_documents")
        .delete()
        .eq(
            "document_id",
            document_id
        )
        .execute()
    )


# ============================================================
# PROCESS ONE PDF
# ============================================================

def process_pdf(
    pdf_path,
    scope
):

    print()
    print("=" * 70)

    print(
        f"Processing: {pdf_path}"
    )

    print("=" * 70)


    # --------------------------------------------------------
    # Extract PDF
    # --------------------------------------------------------

    pages = extract_text_from_pdf(
        pdf_path
    )


    if not pages:

        print(
            "WARNING: No text extracted."
        )

        return


    full_text = "\n\n".join(
        page["text"]
        for page in pages
    )


    # --------------------------------------------------------
    # Identify document type
    # --------------------------------------------------------

    document_type = (
        identify_document_type(
            full_text,
            scope
        )
    )


    # --------------------------------------------------------
    # Account ID
    # --------------------------------------------------------

    account_id = (
        get_account_id_from_filename(
            pdf_path,
            scope
        )
    )


    if scope == "account":

        validate_account_id(
            account_id
        )


    # --------------------------------------------------------
    # Status
    # --------------------------------------------------------

    status = extract_status(
        full_text
    )


    # --------------------------------------------------------
    # Date metadata
    # --------------------------------------------------------

    term_start = None
    term_end = None

    effective_from = None
    updated_at = None


    if scope == "account":

        term_start, term_end = (
            extract_term(
                full_text
            )
        )

    else:

        if document_type == "operations":

            updated_at = (
                extract_updated_date(
                    full_text
                )
            )

        else:

            effective_from = (
                extract_effective_date(
                    full_text
                )
            )


    # --------------------------------------------------------
    # Authority
    # --------------------------------------------------------

    if scope == "account":

        authority = (
            "customer_agreement"
        )

    elif document_type == "support_policy":

        authority = (
            "global_policy"
        )

    elif document_type == (
        "cancellation_service_credit"
    ):

        authority = (
            "global_sop"
        )

    elif document_type == "operations":

        authority = (
            "global_operations"
        )

    else:

        authority = (
            "global_policy"
        )


    # --------------------------------------------------------
    # Display metadata
    # --------------------------------------------------------

    print()
    print("Metadata:")

    print(
        f"  Scope:          {scope}"
    )

    print(
        f"  Type:           {document_type}"
    )

    print(
        f"  Authority:      {authority}"
    )

    print(
        f"  Status:         {status}"
    )


    if account_id:

        print(
            f"  Account ID:     {account_id}"
        )


    if term_start:

        print(
            f"  Term Start:     {term_start}"
        )


    if term_end:

        print(
            f"  Term End:       {term_end}"
        )


    if effective_from:

        print(
            f"  Effective From: "
            f"{effective_from}"
        )


    if updated_at:

        print(
            f"  Updated At:     "
            f"{updated_at}"
        )


    # --------------------------------------------------------
    # Document ID
    # --------------------------------------------------------

    document_id = create_document_id(
        pdf_path
    )


    # --------------------------------------------------------
    # Remove existing chunks
    # --------------------------------------------------------

    delete_existing_document(
        document_id
    )


    # --------------------------------------------------------
    # Chunk
    # --------------------------------------------------------

    chunks = chunk_text(
        full_text
    )


    print()
    print(
        f"Created {len(chunks)} chunks."
    )


    # --------------------------------------------------------
    # Generate embeddings and insert
    # --------------------------------------------------------

    for index, chunk in enumerate(
        chunks
    ):

        print(
            f"Embedding chunk "
            f"{index + 1}/{len(chunks)}..."
        )


        embedding = create_embedding(
            chunk
        )


        row = {

            "document_id":
                document_id,

            "document_name":
                pdf_path.name,

            "content":
                chunk,

            "embedding":
                embedding,

            "scope":
                scope,

            "document_type":
                document_type,

            "account_id":
                account_id,

            "status":
                status,

            "effective_from":
                effective_from,

            "updated_at":
                updated_at,

            "term_start":
                term_start,

            "term_end":
                term_end,

            "authority":
                authority

        }


        (
            supabase
            .table(
                "policy_documents"
            )
            .insert(
                row
            )
            .execute()
        )


    print()
    print("SUCCESS")


# ============================================================
# PROCESS DIRECTORY
# ============================================================

def process_directory(
    directory,
    scope
):
    """
    Process all PDFs inside a directory.
    """

    if not directory.exists():

        raise FileNotFoundError(

            f"Directory does not exist: "
            f"{directory}"

        )


    pdf_files = sorted(
        directory.glob("*.pdf")
    )


    print()
    print(
        f"Found {len(pdf_files)} PDF(s) "
        f"in {directory}"
    )


    successful = 0
    failed = 0


    for pdf_path in pdf_files:

        try:

            process_pdf(
                pdf_path,
                scope
            )


            successful += 1


        except Exception as error:

            failed += 1


            print()
            print(
                f"ERROR processing "
                f"{pdf_path.name}:"
            )

            print(
                error
            )


    return successful, failed


# ============================================================
# MAIN
# ============================================================

def main():

    if not GLOBAL_DIRECTORY.exists():

        raise FileNotFoundError(

            f"Global directory does not exist: "
            f"{GLOBAL_DIRECTORY}"

        )


    if not ACCOUNT_DIRECTORY.exists():

        raise FileNotFoundError(

            f"Accounts directory does not exist: "
            f"{ACCOUNT_DIRECTORY}"

        )


    total_successful = 0
    total_failed = 0


    # ========================================================
    # GLOBAL DOCUMENTS
    # ========================================================

    print()
    print("#" * 70)

    print(
        "PROCESSING GLOBAL DOCUMENTS"
    )

    print("#" * 70)


    successful, failed = (
        process_directory(
            GLOBAL_DIRECTORY,
            "global"
        )
    )


    total_successful += successful
    total_failed += failed


    # ========================================================
    # ACCOUNT DOCUMENTS
    # ========================================================

    print()
    print("#" * 70)

    print(
        "PROCESSING ACCOUNT DOCUMENTS"
    )

    print("#" * 70)


    successful, failed = (
        process_directory(
            ACCOUNT_DIRECTORY,
            "account"
        )
    )


    total_successful += successful
    total_failed += failed


    # ========================================================
    # SUMMARY
    # ========================================================

    print()
    print("=" * 70)

    print(
        "INGESTION COMPLETE"
    )

    print("=" * 70)


    print(
        f"Successful: {total_successful}"
    )

    print(
        f"Failed:     {total_failed}"
    )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    main()