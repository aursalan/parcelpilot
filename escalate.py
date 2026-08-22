import os

from dotenv import load_dotenv
from supabase import create_client
from langsmith import traceable


# ============================================================
# CONFIG
# ============================================================

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")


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
# SUPABASE CLIENT
# ============================================================

supabase = create_client(
    SUPABASE_URL,
    SUPABASE_KEY
)


# ============================================================
# PREPARE ESCALATION
# ============================================================

@traceable(
    name="Prepare Escalation",
    run_type="chain"
)
def prepare_escalation(
    authenticated_user_id,
    subject,
    description
):
    """
    Prepare a support escalation.

    IMPORTANT:
    This function does NOT create a ticket.

    It only prepares the proposed ticket and returns it
    to the application for user confirmation.
    """

    # --------------------------------------------------------
    # Validate inputs
    # --------------------------------------------------------

    if not authenticated_user_id:

        raise ValueError(
            "authenticated_user_id is required."
        )

    if not subject or not subject.strip():

        raise ValueError(
            "subject is required."
        )

    if not description or not description.strip():

        raise ValueError(
            "description is required."
        )

    # --------------------------------------------------------
    # Find user's account
    # --------------------------------------------------------

    account_user_response = (
        supabase
        .table("account_users")
        .select("account_id")
        .eq(
            "user_id",
            authenticated_user_id
        )
        .execute()
    )

    if not account_user_response.data:

        return {
            "success": False,
            "error": (
                "User is not associated with an account."
            )
        }

    account_id = (
        account_user_response
        .data[0]["account_id"]
    )

    # --------------------------------------------------------
    # Return confirmation request
    # --------------------------------------------------------

    return {
        "success": True,
        "requires_confirmation": True,
        "confirmation_type": "create_ticket",

        "ticket_preview": {
            "account_id": account_id,
            "status": "OPEN",
            "subject": subject.strip(),
            "description": description.strip(),
            "channel": "chatbot"
        }
    }


# ============================================================
# CREATE TICKET
# ============================================================

@traceable(
    name="Create Support Ticket",
    run_type="tool"
)
def create_ticket(
    authenticated_user_id,
    subject,
    description,
    channel="chatbot"
):
    """
    Actually create the support ticket.

    This function should only be called after the user has
    explicitly confirmed the proposed escalation.
    """

    # --------------------------------------------------------
    # Validate inputs
    # --------------------------------------------------------

    if not authenticated_user_id:

        raise ValueError(
            "authenticated_user_id is required."
        )

    if not subject or not subject.strip():

        raise ValueError(
            "subject is required."
        )

    if not description or not description.strip():

        raise ValueError(
            "description is required."
        )

    # --------------------------------------------------------
    # Find user's account
    # --------------------------------------------------------

    account_user_response = (
        supabase
        .table("account_users")
        .select("account_id")
        .eq(
            "user_id",
            authenticated_user_id
        )
        .execute()
    )

    if not account_user_response.data:

        return {
            "success": False,
            "error": (
                "User is not associated with an account."
            )
        }

    account_id = (
        account_user_response
        .data[0]["account_id"]
    )

    # --------------------------------------------------------
    # Create ticket
    # --------------------------------------------------------

    ticket_response = (
        supabase
        .table("tickets")
        .insert({
            "account_id": account_id,
            "status": "OPEN",
            "subject": subject.strip(),
            "description": description.strip(),
            "channel": channel
        })
        .execute()
    )

    # --------------------------------------------------------
    # Check result
    # --------------------------------------------------------

    if not ticket_response.data:

        return {
            "success": False,
            "error": (
                "Failed to create support ticket."
            )
        }

    # --------------------------------------------------------
    # Return ticket
    # --------------------------------------------------------

    return {
        "success": True,
        "ticket": ticket_response.data[0]
    }


# ============================================================
# TEST
# ============================================================

def main():

    print()
    print("=" * 70)
    print("ESCALATION CONFIRMATION TEST")
    print("=" * 70)

    authenticated_user_id = input(
        "\nEnter authenticated user ID: "
    ).strip()

    subject = input(
        "Enter ticket subject: "
    ).strip()

    description = input(
        "Enter ticket description: "
    ).strip()

    # --------------------------------------------------------
    # Prepare
    # --------------------------------------------------------

    result = prepare_escalation(
        authenticated_user_id=authenticated_user_id,
        subject=subject,
        description=description
    )

    if not result["success"]:

        print()
        print(
            f"Error: {result['error']}"
        )

        return

    preview = result["ticket_preview"]

    print()
    print("=" * 70)
    print("TICKET PREVIEW")
    print("=" * 70)

    print()
    print(
        f"Subject: {preview['subject']}"
    )

    print(
        f"Description: {preview['description']}"
    )

    print(
        f"Status: {preview['status']}"
    )

    print(
        f"Channel: {preview['channel']}"
    )

    print()

    confirmation = input(
        "Create this ticket? (yes/no): "
    ).strip().lower()

    # --------------------------------------------------------
    # Confirmation
    # --------------------------------------------------------

    if confirmation not in (
        "yes",
        "y"
    ):

        print()
        print(
            "Ticket was NOT created."
        )

        return

    # --------------------------------------------------------
    # Create
    # --------------------------------------------------------

    result = create_ticket(
        authenticated_user_id=authenticated_user_id,
        subject=subject,
        description=description
    )

    print()

    if not result["success"]:

        print(
            f"Error: {result['error']}"
        )

        return

    print(
        "Support ticket created successfully."
    )

    print(
        f"Ticket ID: "
        f"{result['ticket']['ticket_id']}"
    )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()