'use client'

import React, { useState, useRef, useEffect } from 'react'
import { v4 as uuidv4 } from 'uuid'
import { ChatThread, Message } from '@/lib/types'
import { api } from '@/lib/api'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { ScrollArea } from '@/components/ui/scroll-area'
import { ChatMessage } from '@/components/chat-message'
import { ThreadSidebar } from '@/components/thread-sidebar'
import { Send, Loader2 } from 'lucide-react'

export function ChatInterface() {
  const [threads, setThreads] = useState<ChatThread[]>([])
  const [selectedThreadId, setSelectedThreadId] = useState<string | null>(null)
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const scrollRef = useRef<HTMLDivElement>(null)

  const selectedThread = threads.find((t) => t.id === selectedThreadId)

  // Auto-scroll to bottom when messages change
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [selectedThread?.messages])

  const handleNewThread = () => {
    const threadId = uuidv4()
    const newThread: ChatThread = {
      id: threadId,
      title: 'New Chat',
      messages: [],
      createdAt: new Date(),
      updatedAt: new Date(),
    }
    setThreads([newThread, ...threads])
    setSelectedThreadId(threadId)
  }

  const handleDeleteThread = (threadId: string) => {
    setThreads(threads.filter((t) => t.id !== threadId))
    if (selectedThreadId === threadId) {
      const remaining = threads.filter((t) => t.id !== threadId)
      setSelectedThreadId(remaining.length > 0 ? remaining[0].id : null)
    }
  }

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!input.trim() || !selectedThread || isLoading) return

    const userMessage: Message = {
      id: uuidv4(),
      content: input,
      role: 'user',
      timestamp: new Date(),
    }

    // Update thread with user message
    const updatedThreads = threads.map((t) =>
      t.id === selectedThreadId
        ? {
            ...t,
            messages: [...t.messages, userMessage],
            title:
              t.messages.length === 0
                ? input.substring(0, 50)
                : t.title,
            updatedAt: new Date(),
          }
        : t
    )
    setThreads(updatedThreads)
    setInput('')
    setIsLoading(true)

    try {
      const response = await api.createBrief({
        query: input,
        thread_id: selectedThreadId,
      })

      const assistantMessage: Message = {
        id: uuidv4(),
        content: response.result,
        role: 'assistant',
        timestamp: new Date(),
      }

      setThreads((prevThreads) =>
        prevThreads.map((t) =>
          t.id === selectedThreadId
            ? {
                ...t,
                messages: [...t.messages, assistantMessage],
                updatedAt: new Date(),
              }
            : t
        )
      )
    } catch (error) {
      const errorMessage: Message = {
        id: uuidv4(),
        content: 'Sorry, there was an error processing your request. Please try again.',
        role: 'assistant',
        timestamp: new Date(),
      }

      setThreads((prevThreads) =>
        prevThreads.map((t) =>
          t.id === selectedThreadId
            ? {
                ...t,
                messages: [...t.messages, errorMessage],
                updatedAt: new Date(),
              }
            : t
        )
      )
      console.error('Error:', error)
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="flex h-screen bg-background">
      <ThreadSidebar
        threads={threads}
        selectedThreadId={selectedThreadId}
        onSelectThread={setSelectedThreadId}
        onNewThread={handleNewThread}
        onDeleteThread={handleDeleteThread}
      />

      <div className="flex-1 flex flex-col">
        {!selectedThread ? (
          <div className="flex-1 flex items-center justify-center">
            <div className="text-center">
              <h2 className="text-2xl font-bold mb-4">Finance Analyst Chat</h2>
              <p className="text-muted-foreground mb-6">
                Start a new chat to analyze stocks and get financial insights
              </p>
              <Button onClick={handleNewThread} size="lg">
                Start New Chat
              </Button>
            </div>
          </div>
        ) : (
          <>
            <ScrollArea className="flex-1 p-6" ref={scrollRef}>
              <div className="max-w-3xl mx-auto space-y-4">
                {selectedThread.messages.length === 0 ? (
                  <div className="text-center text-muted-foreground py-8">
                    <p>Start the conversation by asking about a stock ticker</p>
                  </div>
                ) : (
                  selectedThread.messages.map((message) => (
                    <ChatMessage key={message.id} message={message} />
                  ))
                )}
                {isLoading && (
                  <div className="flex justify-start">
                    <div className="bg-muted rounded-lg px-4 py-3 flex items-center gap-2">
                      <Loader2 className="h-4 w-4 animate-spin" />
                      <span className="text-sm">Analyzing...</span>
                    </div>
                  </div>
                )}
              </div>
            </ScrollArea>

            <div className="border-t border-border p-4 bg-card">
              <form
                onSubmit={handleSendMessage}
                className="max-w-3xl mx-auto flex gap-3"
              >
                <Input
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  placeholder="Ask about a stock ticker (e.g., AAPL, TSLA)..."
                  disabled={isLoading}
                  className="flex-1"
                />
                <Button
                  type="submit"
                  disabled={isLoading || !input.trim()}
                  size="icon"
                >
                  {isLoading ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Send className="h-4 w-4" />
                  )}
                </Button>
              </form>
            </div>
          </>
        )}
      </div>
    </div>
  )
}
