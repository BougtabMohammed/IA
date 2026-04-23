'use client'

import React from 'react'
import { ChatThread } from '@/lib/types'
import { Button } from '@/components/ui/button'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Plus, MessageSquare, Trash2 } from 'lucide-react'
import { cn } from '@/lib/utils'

interface ThreadSidebarProps {
  threads: ChatThread[]
  selectedThreadId: string | null
  onSelectThread: (threadId: string) => void
  onNewThread: () => void
  onDeleteThread: (threadId: string) => void
}

export function ThreadSidebar({
  threads,
  selectedThreadId,
  onSelectThread,
  onNewThread,
  onDeleteThread,
}: ThreadSidebarProps) {
  return (
    <div className="w-64 border-r border-border bg-card flex flex-col h-full">
      <div className="p-4 border-b border-border">
        <Button
          onClick={onNewThread}
          className="w-full gap-2"
          variant="default"
        >
          <Plus className="h-4 w-4" />
          New Chat
        </Button>
      </div>

      <ScrollArea className="flex-1 p-3">
        <div className="space-y-2">
          {threads.length === 0 ? (
            <p className="text-xs text-muted-foreground p-2">
              No conversations yet. Start a new chat!
            </p>
          ) : (
            threads.map((thread) => (
              <div
                key={thread.id}
                className={cn(
                  'group flex items-center gap-2 p-2 rounded-lg cursor-pointer transition-colors',
                  selectedThreadId === thread.id
                    ? 'bg-primary text-primary-foreground'
                    : 'hover:bg-muted'
                )}
              >
                <MessageSquare className="h-4 w-4 flex-shrink-0" />
                <button
                  onClick={() => onSelectThread(thread.id)}
                  className="flex-1 text-left text-sm truncate hover:underline"
                >
                  {thread.title}
                </button>
                <button
                  onClick={(e) => {
                    e.stopPropagation()
                    onDeleteThread(thread.id)
                  }}
                  className="h-6 w-6 rounded opacity-0 group-hover:opacity-100 hover:bg-red-500/20 flex items-center justify-center transition-opacity"
                >
                  <Trash2 className="h-3 w-3" />
                </button>
              </div>
            ))
          )}
        </div>
      </ScrollArea>
    </div>
  )
}
