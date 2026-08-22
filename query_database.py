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
# GET ORDER
# ============================================================
@traceable(name="Get Order", run_type="tool")
def get_order(
    order_id,
    authenticated_user_id
):
    """
    Retrieve an order belonging to the authenticated user's
    account.

    The account_id is resolved through account_users.
    """

    if not order_id or not order_id.strip():
        raise ValueError(
            "order_id is required."
        )

    if not authenticated_user_id:
        raise ValueError(
            "authenticated_user_id is required."
        )

    # --------------------------------------------------------
    # Find user's account
    # --------------------------------------------------------

    account_response = (
        supabase
        .table("account_users")
        .select("account_id")
        .eq(
            "user_id",
            authenticated_user_id
        )
        .execute()
    )

    if not account_response.data:

        return {
            "success": False,
            "error": (
                "User is not associated with an account."
            )
        }

    account_id = account_response.data[0]["account_id"]

    # --------------------------------------------------------
    # Find order belonging to that account
    # --------------------------------------------------------

    order_response = (
        supabase
        .table("orders")
        .select(
            """
            order_id,
            account_id,
            carrier,
            status,
            booked_at,
            pickup_window_start,
            pickup_window_end,
            pickup_actual_at,
            shipment_fee_inr,
            carrier_fault,
            customer_fault,
            cancellation_requested_at,
            notes
            """
        )
        .eq(
            "order_id",
            order_id
        )
        .eq(
            "account_id",
            account_id
        )
        .execute()
    )

    # --------------------------------------------------------
    # No matching order
    # --------------------------------------------------------

    if not order_response.data:

        return {
            "success": False,
            "error": (
                "Order not found or the authenticated "
                "user does not have access to this order."
            )
        }

    # --------------------------------------------------------
    # Return order
    # --------------------------------------------------------

    return {
        "success": True,
        "order": order_response.data[0]
    }

def print_order(result):

    print()
    print("=" * 70)
    print("ORDER RESULT")
    print("=" * 70)

    if not result["success"]:

        print()
        print(f"Error: {result['error']}")

        return

    order = result["order"]

    print()

    for key, value in order.items():

        print(f"{key}: {value}")

# ============================================================
# GET ACCOUNT
# ============================================================

@traceable(name="Get Account", run_type="tool")
def get_account(
    authenticated_user_id
):
    """
    Retrieve the account belonging to the authenticated user.

    The account_id is resolved through account_users.
    The caller does not provide an account_id.
    """

    # --------------------------------------------------------
    # Validate input
    # --------------------------------------------------------

    if not authenticated_user_id:

        raise ValueError(
            "authenticated_user_id is required."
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
    # Retrieve account
    # --------------------------------------------------------

    account_response = (
        supabase
        .table("accounts")
        .select(
            """
            account_id,
            account_name,
            plan,
            status,
            csm,
            contract_file,
            premium_support,
            notes,
            created_at
            """
        )
        .eq(
            "account_id",
            account_id
        )
        .execute()
    )

    # --------------------------------------------------------
    # Account not found
    # --------------------------------------------------------

    if not account_response.data:

        return {
            "success": False,
            "error": (
                "Account could not be found."
            )
        }

    # --------------------------------------------------------
    # Return account
    # --------------------------------------------------------

    return {
        "success": True,
        "account": account_response.data[0]
    }

# ============================================================
# DISPLAY ACCOUNT
# ============================================================

def print_account(result):

    print()
    print("=" * 70)
    print("ACCOUNT RESULT")
    print("=" * 70)

    if not result["success"]:

        print()
        print(
            f"Error: {result['error']}"
        )

        return

    account = result["account"]

    print()

    for key, value in account.items():

        print(
            f"{key}: {value}"
        )

# ============================================================
# GET TICKET
# ============================================================

@traceable(name="Get Ticket", run_type="tool")
def get_ticket(
    ticket_id,
    authenticated_user_id
):
    """
    Retrieve a ticket belonging to the authenticated user's
    account.

    The account_id is resolved through account_users.

    The caller does not provide an account_id.
    """

    # --------------------------------------------------------
    # Validate inputs
    # --------------------------------------------------------

    if not ticket_id or not ticket_id.strip():

        raise ValueError(
            "ticket_id is required."
        )

    if not authenticated_user_id:

        raise ValueError(
            "authenticated_user_id is required."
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
    # Find ticket belonging to that account
    # --------------------------------------------------------

    ticket_response = (
        supabase
        .table("tickets")
        .select(
            """
            ticket_id,
            account_id,
            created_at,
            status,
            subject,
            description,
            channel,
            assigned_to,
            last_customer_message_at,
            historical_resolution
            """
        )
        .eq(
            "ticket_id",
            ticket_id
        )
        .eq(
            "account_id",
            account_id
        )
        .execute()
    )

    # --------------------------------------------------------
    # No matching ticket
    # --------------------------------------------------------

    if not ticket_response.data:

        return {
            "success": False,
            "error": (
                "Ticket not found or the authenticated "
                "user does not have access to this ticket."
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
# DISPLAY TICKET
# ============================================================

def print_ticket(result):

    print()
    print("=" * 70)
    print("TICKET RESULT")
    print("=" * 70)

    if not result["success"]:

        print()
        print(
            f"Error: {result['error']}"
        )

        return

    ticket = result["ticket"]

    print()

    for key, value in ticket.items():

        print(
            f"{key}: {value}"
        )


# ============================================================
# UPDATE TICKET
# ============================================================
@traceable(name="Update Ticket", run_type="tool")
def update_ticket(
    ticket_id,
    authenticated_user_id,
    subject=None,
    description=None
):
    """
    Update an existing ticket belonging to the
    authenticated user's account.

    Only subject and description can be updated.

    The caller does not provide account_id.
    """

    # --------------------------------------------------------
    # Validate inputs
    # --------------------------------------------------------

    if not ticket_id or not ticket_id.strip():

        raise ValueError(
            "ticket_id is required."
        )

    if not authenticated_user_id:

        raise ValueError(
            "authenticated_user_id is required."
        )

    if subject is None and description is None:

        raise ValueError(
            "At least subject or description must be provided."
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
    # Build update payload
    # --------------------------------------------------------

    update_data = {}

    if subject is not None:

        if not subject.strip():

            return {
                "success": False,
                "error": (
                    "Subject cannot be empty."
                )
            }

        update_data["subject"] = subject.strip()

    if description is not None:

        if not description.strip():

            return {
                "success": False,
                "error": (
                    "Description cannot be empty."
                )
            }

        update_data["description"] = (
            description.strip()
        )

    # --------------------------------------------------------
    # Update ticket
    #
    # account_id is included in the WHERE condition so
    # another user's ticket cannot be modified.
    # --------------------------------------------------------

    ticket_response = (
        supabase
        .table("tickets")
        .update(update_data)
        .eq(
            "ticket_id",
            ticket_id
        )
        .eq(
            "account_id",
            account_id
        )
        .execute()
    )

    # --------------------------------------------------------
    # No matching ticket
    # --------------------------------------------------------

    if not ticket_response.data:

        return {
            "success": False,
            "error": (
                "Ticket not found or the authenticated "
                "user does not have access to this ticket."
            )
        }

    # --------------------------------------------------------
    # Return updated ticket
    # --------------------------------------------------------

    return {
        "success": True,
        "ticket": ticket_response.data[0]
    }

# ============================================================
# CLOSE TICKET
# ============================================================
@traceable(name="Close Ticket", run_type="tool")
def close_ticket(
    ticket_id,
    authenticated_user_id
):
    """
    Close an existing ticket belonging to the
    authenticated user's account.

    The caller does not provide account_id.
    """

    # --------------------------------------------------------
    # Validate inputs
    # --------------------------------------------------------

    if not ticket_id or not ticket_id.strip():

        raise ValueError(
            "ticket_id is required."
        )

    if not authenticated_user_id:

        raise ValueError(
            "authenticated_user_id is required."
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
    # Close ticket
    # --------------------------------------------------------

    ticket_response = (
        supabase
        .table("tickets")
        .update({
            "status": "CLOSED"
        })
        .eq(
            "ticket_id",
            ticket_id
        )
        .eq(
            "account_id",
            account_id
        )
        .execute()
    )

    # --------------------------------------------------------
    # No matching ticket
    # --------------------------------------------------------

    if not ticket_response.data:

        return {
            "success": False,
            "error": (
                "Ticket not found or the authenticated "
                "user does not have access to this ticket."
            )
        }

    # --------------------------------------------------------
    # Return closed ticket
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
    print("DATABASE TOOL TEST")
    print("=" * 70)

    authenticated_user_id = input(
        "\nEnter authenticated user ID: "
    ).strip()

    print()
    print("1. Get Account")
    print("2. Get Order")
    print("3. Get Ticket")
    print("4. Update Ticket")
    print("5. Close Ticket")

    choice = input(
        "\nChoose operation: "
    ).strip()

    # --------------------------------------------------------
    # GET ACCOUNT
    # --------------------------------------------------------

    if choice == "1":

        result = get_account(
            authenticated_user_id
        )

        print_account(result)

    # --------------------------------------------------------
    # GET ORDER
    # --------------------------------------------------------

    elif choice == "2":

        order_id = input(
            "Enter order ID: "
        ).strip()

        result = get_order(
            order_id=order_id,
            authenticated_user_id=authenticated_user_id
        )

        print_order(result)

    # --------------------------------------------------------
    # GET TICKET
    # --------------------------------------------------------

    elif choice == "3":

        ticket_id = input(
            "Enter ticket ID: "
        ).strip()

        result = get_ticket(
            ticket_id=ticket_id,
            authenticated_user_id=authenticated_user_id
        )

        print_ticket(result)

    # --------------------------------------------------------
    # UPDATE TICKET
    # --------------------------------------------------------

    elif choice == "4":

        ticket_id = input(
            "Enter ticket ID: "
        ).strip()

        subject = input(
            "Enter new subject "
            "(leave empty to keep current): "
        )

        description = input(
            "Enter new description "
            "(leave empty to keep current): "
        )

        # Convert empty strings to None
        subject = (
            subject
            if subject.strip()
            else None
        )

        description = (
            description
            if description.strip()
            else None
        )

        result = update_ticket(
            ticket_id=ticket_id,
            authenticated_user_id=(
                authenticated_user_id
            ),
            subject=subject,
            description=description
        )

        print_ticket(result)

    # --------------------------------------------------------
    # CLOSE TICKET
    # --------------------------------------------------------

    elif choice == "5":

        ticket_id = input(
            "Enter ticket ID: "
        ).strip()

        result = close_ticket(
            ticket_id=ticket_id,
            authenticated_user_id=(
                authenticated_user_id
            )
        )

        print_ticket(result)

    else:

        print(
            "Invalid choice."
        )

# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()