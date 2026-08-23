import {
  type NextRequest,
  NextResponse,
} from "next/server";

import { createServerClient } from "@supabase/ssr";

export async function middleware(
  request: NextRequest
) {

  let response =
    NextResponse.next({
      request,
    });


  const supabase =
    createServerClient(
      process.env.NEXT_PUBLIC_SUPABASE_URL!,
      process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
      {
        cookies: {

          getAll() {
            return request.cookies.getAll();
          },

          setAll(cookiesToSet) {

            cookiesToSet.forEach(
              ({ name, value }) => {

                request.cookies.set(
                  name,
                  value
                );
              }
            );


            response =
              NextResponse.next({
                request,
              });


            cookiesToSet.forEach(
              ({ name, value, options }) => {

                response.cookies.set(
                  name,
                  value,
                  options
                );
              }
            );
          },
        },
      }
    );


  const {
    data: {
      user,
    },
  } =
    await supabase.auth.getUser();


  const pathname =
    request.nextUrl.pathname;


  // ----------------------------------------------------------
  // Not authenticated → login
  // ----------------------------------------------------------

  if (
    !user &&
    pathname !== "/login"
  ) {

    return NextResponse.redirect(
      new URL(
        "/login",
        request.url
      )
    );
  }


  // ----------------------------------------------------------
  // Already authenticated → don't show login
  // ----------------------------------------------------------

  if (
    user &&
    pathname === "/login"
  ) {

    return NextResponse.redirect(
      new URL(
        "/",
        request.url
      )
    );
  }


  return response;
}


export const config = {
  matcher: [
    /*
     * Run middleware on application routes,
     * but skip Next.js internals and static files.
     */
    "/((?!_next/static|_next/image|favicon.ico).*)",
  ],
};