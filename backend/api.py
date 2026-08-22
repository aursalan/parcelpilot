import os
import uuid

from typing import Dict

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from pydantic import BaseModel

from agent import (
    SYSTEM_PROMPT,
    run_agent_turn,
    execute_confirmed_action
)


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="ParcelPilot AI Agent",
    version="1.0.0"
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,

    allow_origins=[
        "*"
    ],

    allow_credentials=True,

    allow_methods=[
        "*"
    ],

    allow_headers=[
        "*"
    ]
)


# ============================================================
# CONVERSATION STATE
# ============================================================

conversation_store: Dict[str, dict] = {}


# ============================================================
# REQUEST MODELS
# ============================================================

class ChatRequest(BaseModel):

    conversation_id: str | None = None

    authenticated_user_id: str

    message: str


# ============================================================
# RESPONSE MODEL
# ============================================================

class ChatResponse(BaseModel):

    conversation_id: str

    type: str

    message: str | None = None

    confirmation_required: bool = False

    pending_action: dict | None = None


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
def health():

    return {
        "status": "ok",
        "service": "parcelpilot-agent"
    }


# ============================================================
# CREATE CONVERSATION
# ============================================================

def create_conversation(
    authenticated_user_id: str
):

    conversation_id = str(
        uuid.uuid4()
    )

    conversation_store[
        conversation_id
    ] = {

        "authenticated_user_id":
            authenticated_user_id,

        "messages": [

            {
                "role":
                    "system",

                "content":
                    SYSTEM_PROMPT
            }

        ],

        "pending_action":
            None
    }

    return conversation_id


# ============================================================
# GET CONVERSATION
# ============================================================

def get_conversation(
    conversation_id: str
):

    conversation = (
        conversation_store.get(
            conversation_id
        )
    )

    if not conversation:

        raise HTTPException(
            status_code=404,

            detail=(
                "Conversation not found."
            )
        )

    return conversation


# ============================================================
# CHAT ENDPOINT
# ============================================================

@app.post(
    "/chat",
    response_model=ChatResponse
)
def chat(
    request: ChatRequest
):

    # ========================================================
    # VALIDATE USER
    # ========================================================

    if not request.authenticated_user_id:

        raise HTTPException(
            status_code=400,

            detail=(
                "authenticated_user_id "
                "is required."
            )
        )


    # ========================================================
    # VALIDATE MESSAGE
    # ========================================================

    if not request.message.strip():

        raise HTTPException(
            status_code=400,

            detail=(
                "message cannot be empty."
            )
        )


    # ========================================================
    # CREATE OR LOAD CONVERSATION
    # ========================================================

    if request.conversation_id:

        conversation = get_conversation(
            request.conversation_id
        )

        conversation_id = (
            request.conversation_id
        )

        # ----------------------------------------------------
        # Security:
        # conversation must belong to same user
        # ----------------------------------------------------

        if (
            conversation[
                "authenticated_user_id"
            ]
            != request.authenticated_user_id
        ):

            raise HTTPException(
                status_code=403,

                detail=(
                    "Conversation does not "
                    "belong to this user."
                )
            )

    else:

        conversation_id = (
            create_conversation(
                request.authenticated_user_id
            )
        )

        conversation = (
            conversation_store[
                conversation_id
            ]
        )


    # ========================================================
    # ADD USER MESSAGE
    # ========================================================

    conversation[
        "messages"
    ].append(

        {
            "role":
                "user",

            "content":
                request.message
        }
    )


    # ========================================================
    # CHECK PENDING ACTION
    # ========================================================

    pending_action = (
        conversation[
            "pending_action"
        ]
    )


    if pending_action is not None:

        normalized = (
            request.message
            .strip()
            .lower()
        )


        # ====================================================
        # CONFIRM
        # ====================================================

        if normalized in (
            "yes",
            "y",
            "yes please",
            "please do",
            "go ahead",
            "do it",
            "confirm",
            "confirmed",
            "proceed",
            "proceed please"
        ):

            result = (
                execute_confirmed_action(

                    pending_action=
                        pending_action,

                    authenticated_user_id=
                        request.authenticated_user_id
                )
            )


            # ------------------------------------------------
            # Clear pending action
            # ------------------------------------------------

            conversation[
                "pending_action"
            ] = None


            # ------------------------------------------------
            # Successful mutation
            # ------------------------------------------------

            if result.get(
                "success"
            ):

                action = (
                    result.get(
                        "action"
                    )
                )


                if action == (
                    "close_ticket"
                ):

                    message = (
                        "The ticket has been "
                        "closed successfully."
                    )


                elif action == (
                    "update_ticket"
                ):

                    message = (
                        "The ticket has been "
                        "updated successfully."
                    )


                elif action == (
                    "create_ticket"
                ):

                    message = (
                        "The support ticket has "
                        "been created successfully."
                    )


                else:

                    message = (
                        "The requested action "
                        "was completed successfully."
                    )


            else:

                message = (
                    "I could not complete the action: "
                    f"{result.get('error')}"
                )


            # ------------------------------------------------
            # Store assistant response
            # ------------------------------------------------

            conversation[
                "messages"
            ].append(

                {
                    "role":
                        "assistant",

                    "content":
                        message
                }
            )


            return ChatResponse(

                conversation_id=
                    conversation_id,

                type=
                    "message",

                message=
                    message
            )


        # ====================================================
        # REJECT
        # ====================================================

        if normalized in (
            "no",
            "n",
            "nope",
            "don't",
            "dont",
            "cancel",
            "cancel it",
            "never mind",
            "nevermind"
        ):

            conversation[
                "pending_action"
            ] = None


            message = (
                "Okay. I won't perform "
                "that action."
            )


            conversation[
                "messages"
            ].append(

                {
                    "role":
                        "assistant",

                    "content":
                        message
                }
            )


            return ChatResponse(

                conversation_id=
                    conversation_id,

                type=
                    "message",

                message=
                    message
            )


        # ====================================================
        # AMBIGUOUS CONFIRMATION
        # ====================================================

        return ChatResponse(

            conversation_id=
                conversation_id,

            type=
                "confirmation_required",

            message=(
                "Please confirm with "
                "'yes' or 'no'."
            ),

            confirmation_required=True,

            pending_action=
                pending_action
        )


    # ========================================================
    # NORMAL AGENT TURN
    # ========================================================

    result = run_agent_turn(

        messages=
            conversation[
                "messages"
            ],

        authenticated_user_id=
            request.authenticated_user_id
    )


    # ========================================================
    # CONFIRMATION REQUIRED
    # ========================================================

    if (
        result.get(
            "type"
        )
        == "confirmation_required"
    ):

        conversation[
            "pending_action"
        ] = result.get(
            "pending_action"
        )


        pending_action = (
            conversation[
                "pending_action"
            ]
        )


        action = (
            pending_action.get(
                "action"
            )
        )


        # ----------------------------------------------------
        # Close
        # ----------------------------------------------------

        if action == (
            "close_ticket"
        ):

            ticket = (
                pending_action.get(
                    "ticket"
                )
            )


            if ticket:

                message = (
                    f"Ticket "
                    f"{ticket.get('ticket_id')} "
                    f"is currently "
                    f"{ticket.get('status')}."
                    "\n\n"
                    f"Subject: "
                    f"{ticket.get('subject')}"
                    "\n\n"
                    "Before closing it, I need "
                    "your explicit confirmation."
                    "\n\n"
                    "Are you sure you want to "
                    "close this ticket?"
                )

            else:

                message = (
                    "Before closing this ticket, "
                    "I need your explicit confirmation."
                )


        # ----------------------------------------------------
        # Update
        # ----------------------------------------------------

        elif action == (
            "update_ticket"
        ):

            ticket = (
                pending_action.get(
                    "ticket"
                )
            )


            description = (
                pending_action.get(
                    "description"
                )
            )


            if ticket:

                message = (
                    f"Ticket "
                    f"{ticket.get('ticket_id')} "
                    f"is currently "
                    f"{ticket.get('status')}."
                    "\n\n"
                    "Requested update:"
                    "\n"
                    f"{description}"
                    "\n\n"
                    "Would you like me to "
                    "apply this update?"
                )

            else:

                message = (
                    "Would you like me to "
                    "apply this update?"
                )


        # ----------------------------------------------------
        # Create
        # ----------------------------------------------------

        elif action == (
            "create_ticket"
        ):

            preview = (
                pending_action.get(
                    "ticket_preview"
                )
            )


            if preview:

                message = (
                    "I can create the following "
                    "support ticket:"
                    "\n\n"
                    f"Subject: "
                    f"{preview.get('subject')}"
                    "\n\n"
                    f"Description: "
                    f"{preview.get('description')}"
                    "\n\n"
                    "Would you like me to "
                    "create this ticket?"
                )

            else:

                message = (
                    "A support ticket is ready "
                    "to be created."
                )


        else:

            message = (
                "I need your confirmation "
                "before performing this action."
            )


        # ----------------------------------------------------
        # Store assistant confirmation message
        # ----------------------------------------------------

        conversation[
            "messages"
        ].append(

            {
                "role":
                    "assistant",

                "content":
                    message
            }
        )


        return ChatResponse(

            conversation_id=
                conversation_id,

            type=
                "confirmation_required",

            message=
                message,

            confirmation_required=
                True,

            pending_action=
                pending_action
        )


    # ========================================================
    # NORMAL RESPONSE
    # ========================================================

    message = (
        result.get(
            "content"
        )
    )


    conversation[
        "messages"
    ].append(

        {
            "role":
                "assistant",

            "content":
                message
        }
    )


    return ChatResponse(

        conversation_id=
            conversation_id,

        type=
            "message",

        message=
            message
    )