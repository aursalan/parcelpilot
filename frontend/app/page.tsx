"use client";

import {
  FormEvent,
  useEffect,
  useRef,
  useState,
} from "react";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { createClient } from "@/lib/supabase/client";

type Message = {
  role: "user" | "assistant";
  content: string;
};

// ==================================================
// MARKDOWN MESSAGE
// ==================================================

function MarkdownMessage({
  content,
}: {
  content: string;
}) {
  return (
    <div className="select-text text-[14px] leading-7 text-[#171717] caret-transparent">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          p: ({ children }) => (
            <p className="whitespace-pre-wrap [&:not(:first-child)]:mt-4 caret-transparent">
              {children}
            </p>
          ),

          h1: ({ children }) => (
            <h1 className="mb-3 mt-6 select-none text-[22px] font-semibold leading-tight tracking-[-0.025em] first:mt-0 caret-transparent">
              {children}
            </h1>
          ),

          h2: ({ children }) => (
            <h2 className="mb-3 mt-6 select-none text-[18px] font-semibold leading-tight tracking-[-0.02em] first:mt-0 caret-transparent">
              {children}
            </h2>
          ),

          h3: ({ children }) => (
            <h3 className="mb-2 mt-5 select-none text-[15px] font-semibold leading-tight first:mt-0 caret-transparent">
              {children}
            </h3>
          ),

          strong: ({ children }) => (
            <strong className="font-semibold text-[#171717] caret-transparent">
              {children}
            </strong>
          ),

          em: ({ children }) => (
            <em className="caret-transparent">{children}</em>
          ),

          a: ({ children, href }) => (
            <a
              href={href}
              target="_blank"
              rel="noreferrer"
              className="
                caret-transparent
                text-[#171717]
                underline
                underline-offset-2
                decoration-[#a1a1a1]
                hover:decoration-[#171717]
              "
            >
              {children}
            </a>
          ),

          ul: ({ children }) => (
            <ul className="my-3 list-disc space-y-1.5 pl-6 caret-transparent">
              {children}
            </ul>
          ),

          ol: ({ children }) => (
            <ol className="my-3 list-decimal space-y-1.5 pl-6 caret-transparent">
              {children}
            </ol>
          ),

          li: ({ children }) => (
            <li className="pl-1 caret-transparent">{children}</li>
          ),

          blockquote: ({ children }) => (
            <blockquote className="my-4 border-l-2 border-[#d4d4d4] pl-4 text-[#666666] caret-transparent">
              {children}
            </blockquote>
          ),

          hr: () => (
            <hr className="my-6 border-[#eaeaea]" />
          ),

          code: ({
            className,
            children,
            ...props
          }) => {
            const isBlock =
              /language-/.test(className || "");

            if (isBlock) {
              return (
                <code
                  className="font-mono text-[12.5px] leading-6 text-[#171717] caret-transparent"
                  {...props}
                >
                  {children}
                </code>
              );
            }

            return (
              <code
                className="
                  rounded-[4px]
                  border
                  border-[#eaeaea]
                  bg-[#fafafa]
                  px-1.5
                  py-0.5
                  font-mono
                  text-[12px]
                  text-[#171717]
                  caret-transparent
                "
                {...props}
              >
                {children}
              </code>
            );
          },

          pre: ({ children }) => (
            <pre
              className="
                my-4
                overflow-x-auto
                rounded-[8px]
                border
                border-[#eaeaea]
                bg-[#fafafa]
                p-4
                font-mono
                text-[12.5px]
                leading-6
                caret-transparent
              "
            >
              {children}
            </pre>
          ),

          table: ({ children }) => (
            <div className="my-4 overflow-x-auto rounded-[8px] border border-[#eaeaea] caret-transparent">
              <table className="w-full border-collapse text-[13px]">
                {children}
              </table>
            </div>
          ),

          thead: ({ children }) => (
            <thead className="bg-[#fafafa] caret-transparent">
              {children}
            </thead>
          ),

          tbody: ({ children }) => (
            <tbody className="caret-transparent">
              {children}
            </tbody>
          ),

          tr: ({ children }) => (
            <tr className="border-b border-[#eaeaea] last:border-b-0 caret-transparent">
              {children}
            </tr>
          ),

          th: ({ children }) => (
            <th className="px-3 py-2.5 text-left font-medium text-[#171717] caret-transparent">
              {children}
            </th>
          ),

          td: ({ children }) => (
            <td className="px-3 py-2.5 text-[#555555] caret-transparent">
              {children}
            </td>
          ),
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}

// ==================================================
// TYPING INDICATOR
// ==================================================

function TypingIndicator() {
  return (
    <div className="flex items-center gap-1.5 py-1 select-none caret-transparent">
      <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-[#999999]" />
      <span
        className="h-1.5 w-1.5 animate-pulse rounded-full bg-[#999999]"
        style={{ animationDelay: "150ms" }}
      />
      <span
        className="h-1.5 w-1.5 animate-pulse rounded-full bg-[#999999]"
        style={{ animationDelay: "300ms" }}
      />
    </div>
  );
}

// ==================================================
// PAGE
// ==================================================

export default function HomePage() {
  const [messages, setMessages] =
    useState<Message[]>([]);

  const [input, setInput] = useState("");

  const [loading, setLoading] =
    useState(false);

  const [conversationId, setConversationId] =
    useState<string | null>(null);

  const [userEmail, setUserEmail] =
    useState("");

  const messagesEndRef =
    useRef<HTMLDivElement>(null);

  // ==================================================
  // CURRENT USER
  // ==================================================

  useEffect(() => {
    async function loadUser() {
      const supabase = createClient();

      const {
        data: { user },
      } = await supabase.auth.getUser();

      if (user?.email) {
        setUserEmail(user.email);
      }
    }

    loadUser();
  }, []);

  // ==================================================
  // AUTO SCROLL
  // ==================================================

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages, loading]);

  // ==================================================
  // SEND MESSAGE
  // ==================================================

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    const text = input.trim();

    if (!text || loading) {
      return;
    }

    setMessages((previous) => [
      ...previous,
      {
        role: "user",
        content: text,
      },
    ]);

    setInput("");
    setLoading(true);

    try {
      const response = await fetch("/api/chat", {
        method: "POST",

        headers: {
          "Content-Type": "application/json",
        },

        body: JSON.stringify({
          conversation_id: conversationId,
          message: text,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.error || "Failed to send message"
        );
      }

      if (data.conversation_id) {
        setConversationId(
          data.conversation_id
        );
      }

      if (data.message) {
        setMessages((previous) => [
          ...previous,
          {
            role: "assistant",
            content: data.message,
          },
        ]);
      }
    } catch (error) {
      console.error(error);

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content:
            "Something went wrong while processing your request. Please try again.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  // ==================================================
  // LOGOUT
  // ==================================================

  async function handleLogout() {
    const supabase = createClient();

    await supabase.auth.signOut();

    window.location.href = "/login";
  }

  // ==================================================
  // NEW CHAT
  // ==================================================

  function handleNewChat() {
    setMessages([]);
    setConversationId(null);
    setInput("");
  }

  // ==================================================
  // UI
  // ==================================================

  return (
    <main className="flex h-screen flex-col bg-white font-sans text-[#171717] antialiased caret-transparent">

      {/* Header */}
      <header className="border-b border-[#eaeaea] bg-white">
        <div className="mx-auto flex h-[60px] w-full max-w-5xl items-center justify-between px-5">

          <span className="select-none text-[14px] font-medium tracking-[-0.01em] text-[#171717] caret-transparent">
            Support
          </span>

          <div className="flex items-center gap-3">

            <span className="hidden max-w-[220px] select-none truncate text-[12px] text-[#666666] caret-transparent sm:block">
              {userEmail || "guest"}
            </span>

            <button
              onClick={handleLogout}
              className="
                flex
                h-8
                select-none
                items-center
                rounded-[6px]
                border
                border-[#eaeaea]
                bg-white
                px-3
                text-[12px]
                font-medium
                text-[#171717]
                caret-transparent
                transition-colors
                hover:border-[#d4d4d4]
                hover:bg-[#fafafa]
              "
            >
              Sign out
            </button>

          </div>
        </div>
      </header>

      {/* Chat */}
      <div className="flex min-h-0 flex-1 flex-col">

        <div className="flex-1 overflow-y-auto">

          <div className="mx-auto w-full max-w-3xl px-5 py-10">

            {/* Empty State */}
            {messages.length === 0 && (
              <div className="flex min-h-[calc(100vh-240px)] items-center justify-center">

                <div className="w-full max-w-[460px]">

                  <div className="mb-8 text-center">

                    <h1 className="select-none text-[36px] font-semibold leading-tight tracking-[-0.04em] text-[#171717] caret-transparent">
                      How can I help?
                    </h1>

                    <p className="mt-3 select-none text-[14px] leading-6 text-[#666666] caret-transparent">
                      Ask about tickets, orders, policies,
                      or support requests.
                    </p>

                  </div>

                  <div className="space-y-2">

                    {[
                      "Show me my open tickets",
                      "What is the status of my latest ticket?",
                      "Create a support ticket",
                      "What are my account policies?",
                    ].map((suggestion) => (
                      <button
                        key={suggestion}
                        onClick={() =>
                          setInput(suggestion)
                        }
                        className="
                          flex
                          w-full
                          select-none
                          items-center
                          justify-between
                          rounded-[6px]
                          border
                          border-[#eaeaea]
                          bg-white
                          px-4
                          py-3.5
                          text-left
                          text-[13px]
                          text-[#444444]
                          caret-transparent
                          transition-all
                          hover:border-[#d4d4d4]
                          hover:bg-[#fafafa]
                          hover:text-[#171717]
                        "
                      >
                        <span className="caret-transparent">
                          {suggestion}
                        </span>

                        <span className="ml-4 select-none text-[11px] text-[#999999] caret-transparent">
                          Select
                        </span>
                      </button>
                    ))}

                  </div>
                </div>
              </div>
            )}

            {/* Messages */}
            {messages.length > 0 && (
              <div className="space-y-8">

                {messages.map(
                  (message, index) => {
                    const isUser =
                      message.role === "user";

                    return (
                      <div
                        key={index}
                        className={
                          isUser
                            ? "flex justify-end"
                            : "flex justify-start"
                        }
                      >

                        <div
                          className={
                            isUser
                              ? `
                                max-w-[78%]
                                rounded-[8px]
                                border
                                border-[#eaeaea]
                                bg-[#fafafa]
                                px-4
                                py-3
                                text-[14px]
                                leading-6
                                text-[#171717]
                                caret-transparent
                              `
                              : `
                                max-w-[85%]
                                py-0.5
                                caret-transparent
                              `
                          }
                        >

                          {isUser ? (
                            <p className="select-text whitespace-pre-wrap caret-transparent">
                              {message.content}
                            </p>
                          ) : (
                            <MarkdownMessage
                              content={message.content}
                            />
                          )}

                        </div>
                      </div>
                    );
                  }
                )}

                {loading && <TypingIndicator />}

                <div ref={messagesEndRef} />

              </div>
            )}

          </div>
        </div>

        {/* Input */}
        <div className="border-t border-[#eaeaea] bg-white">

          <div className="mx-auto w-full max-w-3xl px-5 py-4">

            <form onSubmit={handleSubmit}>

              <div
                className="
                  relative
                  flex
                  items-end
                  rounded-[8px]
                  border
                  border-[#d4d4d4]
                  bg-white
                  transition-colors
                  focus-within:border-[#171717]
                  focus-within:ring-2
                  focus-within:ring-[#171717]/10
                "
              >

                <textarea
                  value={input}
                  onChange={(event) =>
                    setInput(event.target.value)
                  }
                  onKeyDown={(event) => {
                    if (
                      event.key === "Enter" &&
                      !event.shiftKey
                    ) {
                      event.preventDefault();

                      if (
                        input.trim() &&
                        !loading
                      ) {
                        event.currentTarget.form?.requestSubmit();
                      }
                    }
                  }}
                  disabled={loading}
                  rows={1}
                  placeholder="Message..."
                  className="
                    max-h-32
                    min-h-[48px]
                    flex-1
                    resize-none
                    bg-transparent
                    px-4
                    py-3
                    text-[14px]
                    leading-6
                    text-[#171717]
                    outline-none
                    placeholder:text-[#999999]
                    caret-[#171717]
                  "
                />

                <button
                  type="submit"
                  disabled={
                    loading || !input.trim()
                  }
                  className="
                    m-1.5
                    h-8
                    shrink-0
                    select-none
                    rounded-[6px]
                    bg-[#171717]
                    px-3
                    text-[12px]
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
                  {loading ? "..." : "Send"}
                </button>

              </div>
            </form>

            <div className="mt-2.5 flex items-center justify-between px-0.5">

              <p className="select-none text-[10px] leading-5 text-[#999999] caret-transparent">
                AI can make mistakes. Verify important
                information.
              </p>

              {messages.length > 0 && (
                <button
                  onClick={handleNewChat}
                  className="
                    select-none
                    text-[10px]
                    text-[#999999]
                    caret-transparent
                    transition-colors
                    hover:text-[#171717]
                  "
                >
                  New chat
                </button>
              )}

            </div>

          </div>
        </div>

      </div>
    </main>
  );
}