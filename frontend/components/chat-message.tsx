'use client'

import React from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Message } from '@/lib/types'
import { cn } from '@/lib/utils'

interface ChatMessageProps {
  message: Message
}

export function ChatMessage({ message }: ChatMessageProps) {
  const isUser = message.role === 'user'

  return (
    <div
      className={cn(
        'flex w-full gap-3 mb-4 animate-in',
        isUser ? 'justify-end' : 'justify-start'
      )}
    >
      <div
        className={cn(
          'max-w-xs lg:max-w-md xl:max-w-lg rounded-lg px-4 py-3',
          isUser
            ? 'bg-primary text-primary-foreground'
            : 'bg-muted text-foreground'
        )}
      >
        {isUser ? (
          <p className="text-sm">{message.content}</p>
        ) : (
          <div className="markdown text-sm prose prose-sm dark:prose-invert prose-p:my-2 prose-headings:mt-3 prose-headings:mb-2 prose-ul:my-2 prose-li:my-0">
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                h1: ({ ...props }) => (
                  <h1 className="text-lg font-bold mt-3 mb-2" {...props} />
                ),
                h2: ({ ...props }) => (
                  <h2 className="text-base font-bold mt-2 mb-1" {...props} />
                ),
                h3: ({ ...props }) => (
                  <h3 className="text-sm font-bold mt-2 mb-1" {...props} />
                ),
                p: ({ ...props }) => <p className="my-2" {...props} />,
                ul: ({ ...props }) => (
                  <ul className="list-disc list-inside my-2 space-y-1" {...props} />
                ),
                ol: ({ ...props }) => (
                  <ol
                    className="list-decimal list-inside my-2 space-y-1"
                    {...props}
                  />
                ),
                li: ({ ...props }) => <li className="ml-2" {...props} />,
                code: ({ inline, ...props }) =>
                  inline ? (
                    <code
                      className="bg-black/20 px-1.5 py-0.5 rounded text-xs font-mono"
                      {...props}
                    />
                  ) : (
                    <code {...props} />
                  ),
                pre: ({ ...props }) => (
                  <pre className="bg-black/30 p-3 rounded my-2 overflow-x-auto text-xs" {...props} />
                ),
                blockquote: ({ ...props }) => (
                  <blockquote
                    className="border-l-4 border-current opacity-75 pl-3 italic my-2"
                    {...props}
                  />
                ),
                a: ({ ...props }) => (
                  <a className="underline opacity-90 hover:opacity-100" {...props} />
                ),
                table: ({ ...props }) => (
                  <div className="overflow-x-auto my-2">
                    <table className="border-collapse border border-current" {...props} />
                  </div>
                ),
                th: ({ ...props }) => (
                  <th className="border border-current px-2 py-1 opacity-75" {...props} />
                ),
                td: ({ ...props }) => (
                  <td className="border border-current px-2 py-1" {...props} />
                ),
              }}
            >
              {message.content}
            </ReactMarkdown>
          </div>
        )}
      </div>
    </div>
  )
}
