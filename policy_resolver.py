import os
import json

from dotenv import load_dotenv
from openai import OpenAI
from langsmith import traceable


# ============================================================
# CONFIG
# ============================================================

load_dotenv()

NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")

MODEL_NAME = "nvidia/nemotron-3-ultra-550b-a55b"

NVIDIA_BASE_URL = (
    "https://integrate.api.nvidia.com/v1"
)


# ============================================================
# VALIDATE ENVIRONMENT
# ============================================================

if not NVIDIA_API_KEY:
    raise ValueError(
        "NVIDIA_API_KEY is missing from .env"
    )


# ============================================================
# NVIDIA CLIENT
# ============================================================

client = OpenAI(
    base_url=NVIDIA_BASE_URL,
    api_key=NVIDIA_API_KEY
)


# ============================================================
# POLICY RESOLVER
# ============================================================
@traceable(name="Resolve Policy", run_type="tool")
def resolve_policy(
    question,
    retrieved_documents
):
    """
    Determine which retrieved policy applies.

    Policy hierarchy:

        Account-specific policy
                ↓
             overrides
                ↓
        Global policy

    The account policy only overrides a global policy
    when it addresses the same issue.
    """

    if not question or not question.strip():
        raise ValueError(
            "Question cannot be empty."
        )

    if not retrieved_documents:
        raise ValueError(
            "No policy documents were retrieved."
        )

    # --------------------------------------------------------
    # Separate evidence
    # --------------------------------------------------------

    account_documents = [
        document
        for document in retrieved_documents
        if document.get("scope") == "account"
    ]

    global_documents = [
        document
        for document in retrieved_documents
        if document.get("scope") == "global"
    ]

    # --------------------------------------------------------
    # Build evidence
    # --------------------------------------------------------

    evidence = []

    for document in account_documents:

        evidence.append({
            "source_type": "ACCOUNT",
            "document_name": document.get(
                "document_name"
            ),
            "account_id": document.get(
                "account_id"
            ),
            "status": document.get(
                "status"
            ),
            "term_start": document.get(
                "term_start"
            ),
            "term_end": document.get(
                "term_end"
            ),
            "content": document.get(
                "content"
            )
        })

    for document in global_documents:

        evidence.append({
            "source_type": "GLOBAL",
            "document_name": document.get(
                "document_name"
            ),
            "status": document.get(
                "status"
            ),
            "effective_from": document.get(
                "effective_from"
            ),
            "updated_at": document.get(
                "updated_at"
            ),
            "content": document.get(
                "content"
            )
        })

    # --------------------------------------------------------
    # System prompt
    # --------------------------------------------------------

    system_prompt = """
You are a policy resolution engine for a logistics
customer-support system.

Your job is to determine which retrieved policy rules
apply to the user's question.

POLICY HIERARCHY:

1. Account-specific policies have higher authority than
   global policies.

2. An account-specific policy overrides a global policy
   ONLY when the account-specific policy addresses the
   same subject, condition, or rule.

3. If the account-specific policy does not address the
   issue, use the relevant global policy.

4. If both policies apply and do not conflict, both can
   apply.

5. Never invent a policy that is not present in the
   supplied evidence.

6. Do not use information from your general knowledge.

7. Do not assume an account-specific policy overrides
   unrelated global policies.

8. Current account agreements are valid only within their
   supplied term dates.

9. DEPRECATED global policies must not be treated as the
   governing policy.

10. You are only resolving policy. Do not perform actions.

Return ONLY valid JSON.

Use exactly this structure:

{
    "decision": "ACCOUNT_POLICY",
    "applicable_rule": "string",
    "source_document": "string",
    "override_applied": true,
    "reason": "string",
    "confidence": "HIGH"
}

Allowed values for "decision":

ACCOUNT_POLICY
GLOBAL_POLICY
BOTH
INSUFFICIENT_EVIDENCE

Allowed values for "confidence":

HIGH
MEDIUM
LOW

Meaning:

ACCOUNT_POLICY:
The account-specific policy directly governs the question.

GLOBAL_POLICY:
No applicable account-specific override exists, so the
global policy governs.

BOTH:
Both policies independently apply and do not conflict.

INSUFFICIENT_EVIDENCE:
The supplied evidence does not contain enough information
to determine the applicable policy.
"""

    # --------------------------------------------------------
    # User prompt
    # --------------------------------------------------------

    user_prompt = f"""
USER QUESTION:

{question}


RETRIEVED POLICY EVIDENCE:

{json.dumps(
    evidence,
    indent=2,
    ensure_ascii=False
)}


Determine which policy applies.

Remember:

- Account-specific policy has higher precedence when it
  addresses the same issue.
- Global policy is the fallback.
- Do not invent information.
- Use only the supplied evidence.
- Return ONLY valid JSON.
"""

    # --------------------------------------------------------
    # NVIDIA API CALL
    # --------------------------------------------------------

    response = client.chat.completions.create(
        model=MODEL_NAME,

        messages=[
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],

        temperature=0.1,

        top_p=0.7,

        max_tokens=1024,

        stream=False,

        response_format={
            "type": "json_object"
        }
    )

    # --------------------------------------------------------
    # Extract response
    # --------------------------------------------------------

    content = (
        response
        .choices[0]
        .message
        .content
    )

    if not content:
        raise ValueError(
            "NVIDIA returned an empty response."
        )

    # --------------------------------------------------------
    # Parse JSON
    # --------------------------------------------------------

    try:

        result = json.loads(
            content
        )

    except json.JSONDecodeError as error:

        raise ValueError(
            "NVIDIA returned invalid JSON:\n"
            f"{content}"
        ) from error

    # --------------------------------------------------------
    # Validate fields
    # --------------------------------------------------------

    required_fields = [
        "decision",
        "applicable_rule",
        "source_document",
        "override_applied",
        "reason",
        "confidence"
    ]

    for field in required_fields:

        if field not in result:

            raise ValueError(
                f"Policy resolver response is missing "
                f"field: {field}"
            )

    return result


# ============================================================
# DISPLAY RESULT
# ============================================================

def print_resolution(result):

    print()
    print("=" * 70)
    print("POLICY RESOLUTION")
    print("=" * 70)

    print()

    print(
        f"Decision: "
        f"{result['decision']}"
    )

    print()

    print("Applicable Rule:")

    print(
        result["applicable_rule"]
    )

    print()

    print(
        f"Source Document: "
        f"{result['source_document']}"
    )

    print()

    print(
        f"Override Applied: "
        f"{result['override_applied']}"
    )

    print()

    print("Reason:")

    print(
        result["reason"]
    )

    print()

    print(
        f"Confidence: "
        f"{result['confidence']}"
    )


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    print(
        "NVIDIA policy resolver loaded successfully."
    )