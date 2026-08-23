import { NextResponse } from "next/server";
import { createClient } from "@/lib/supabase/server";

export async function POST(request: Request) {
  try {
    // --------------------------------------------------------
    // Get authenticated Supabase user
    // --------------------------------------------------------

    const supabase = await createClient();

    const {
      data: { user },
    } = await supabase.auth.getUser();

    if (!user) {
      return NextResponse.json(
        {
          error: "Unauthorized",
        },
        {
          status: 401,
        }
      );
    }

    // --------------------------------------------------------
    // Get request body
    // --------------------------------------------------------

    const body = await request.json();

    const {
      conversation_id,
      message,
    } = body;

    if (
      !message ||
      typeof message !== "string"
    ) {
      return NextResponse.json(
        {
          error: "Message is required",
        },
        {
          status: 400,
        }
      );
    }

    // --------------------------------------------------------
    // Call Render backend
    // --------------------------------------------------------

    const response = await fetch(
      `${process.env.PARCELPILOT_API_URL}/chat`,
      {
        method: "POST",

        headers: {
          "Content-Type": "application/json",
        },

        body: JSON.stringify({
          conversation_id:
            conversation_id ?? null,

          authenticated_user_id:
            user.id,

          message,
        }),

        cache: "no-store",
      }
    );

    // --------------------------------------------------------
    // Handle Render error
    // --------------------------------------------------------

    if (!response.ok) {
      const errorText =
        await response.text();

      console.error(
        "Render API error:",
        errorText
      );

      return NextResponse.json(
        {
          error:
            "Agent backend failed",
        },
        {
          status: 502,
        }
      );
    }

    // --------------------------------------------------------
    // Return agent response
    // --------------------------------------------------------

    const data =
      await response.json();

    return NextResponse.json(data);

  } catch (error) {

    console.error(
      "Chat API error:",
      error
    );

    return NextResponse.json(
      {
        error:
          "Something went wrong",
      },
      {
        status: 500,
      }
    );
  }
}