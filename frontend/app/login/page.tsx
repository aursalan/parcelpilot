"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";

import { createClient } from "@/lib/supabase/client";

export default function LoginPage() {
  const router = useRouter();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setLoading(true);
    setError("");

    const supabase = createClient();

    const { error } = await supabase.auth.signInWithPassword({
      email,
      password,
    });

    if (error) {
      setError(error.message);
      setLoading(false);
      return;
    }

    router.push("/");
    router.refresh();
  }

  return (
    <main className="flex min-h-screen flex-col bg-white font-sans text-[#171717] antialiased caret-transparent">
      {/* Header */}
      <header className="border-b border-[#eaeaea] bg-white">
        <div className="mx-auto flex h-15 w-full max-w-5xl items-center px-5">
          <span className="select-none text-[14px] font-medium tracking-[-0.01em] text-[#171717] caret-transparent">
            Support
          </span>
        </div>
      </header>

      {/* Login */}
      <div className="flex flex-1 items-center justify-center px-5 py-12">
        <div className="w-full max-w-95">

          {/* Heading */}
          <div className="mb-8 text-center">
            <h1 className="select-none text-[28px] font-semibold leading-tight tracking-[-0.035em] text-[#171717] caret-transparent">
              Welcome back
            </h1>

            <p className="mt-2 text-[13px] leading-5 text-[#666666] select-none caret-transparent">
              Sign in to continue to your support workspace.
            </p>
          </div>

          {/* Login Card */}
          <div className="rounded-[10px] border border-[#eaeaea] bg-white p-6">

            <form onSubmit={handleLogin} className="space-y-5">

              {/* Email */}
              <div>
                <label
                  htmlFor="email"
                  className="mb-2 block select-none text-[13px] font-medium text-[#171717] caret-transparent"
                >
                  Email
                </label>

                <input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  required
                  autoComplete="email"
                  placeholder="you@example.com"
                  className="
                    h-10.5
                    w-full
                    rounded-[6px]
                    border
                    border-[#d4d4d4]
                    bg-white
                    px-3
                    text-[13px]
                    text-[#171717]
                    outline-none
                    placeholder:text-[#999999]
                    caret-[#171717]
                    transition-colors
                    hover:border-[#b8b8b8]
                    focus:border-[#171717]
                    focus:ring-2
                    focus:ring-[#171717]/10
                  "
                />
              </div>

              {/* Password */}
              <div>
                <label
                  htmlFor="password"
                  className="mb-2 block select-none text-[13px] font-medium text-[#171717] caret-transparent"
                >
                  Password
                </label>

                <input
                  id="password"
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  required
                  autoComplete="current-password"
                  placeholder="Enter your password"
                  className="
                    h-[42px]
                    w-full
                    rounded-[6px]
                    border
                    border-[#d4d4d4]
                    bg-white
                    px-3
                    text-[13px]
                    text-[#171717]
                    outline-none
                    placeholder:text-[#999999]
                    caret-[#171717]
                    transition-colors
                    hover:border-[#b8b8b8]
                    focus:border-[#171717]
                    focus:ring-2
                    focus:ring-[#171717]/10
                  "
                />
              </div>

              {/* Error */}
              {error && (
                <div className="rounded-[6px] border border-[#f0cfcf] bg-[#fff7f7] px-3 py-2.5">
                  <p className="select-none text-[12px] leading-5 text-[#c33] caret-transparent">
                    {error}
                  </p>
                </div>
              )}

              {/* Button */}
              <button
                type="submit"
                disabled={loading}
                className="
                  h-[42px]
                  w-full
                  rounded-[6px]
                  bg-[#171717]
                  text-[13px]
                  font-medium
                  text-white
                  caret-transparent
                  transition-colors
                  hover:bg-[#333333]
                  disabled:cursor-not-allowed
                  disabled:bg-[#eaeaea]
                  disabled:text-[#999999]
                "
              >
                {loading ? "Signing in..." : "Sign in"}
              </button>
            </form>
          </div>

          {/* Footer */}
          <p className="mt-5 select-none text-center text-[11px] leading-5 text-[#999999] caret-transparent">
            Secure access to your support workspace.
          </p>
        </div>
      </div>
    </main>
  );
}