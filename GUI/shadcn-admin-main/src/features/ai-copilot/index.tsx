import { useEffect, useRef, useState } from 'react'
import { Send, Sparkles, User } from 'lucide-react'
import { cn } from '@/lib/utils'
import { apiClient } from '@/lib/api-client'
import { Button } from '@/components/ui/button'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Skeleton } from '@/components/ui/skeleton'
import { ConfigDrawer } from '@/components/config-drawer'
import { Header } from '@/components/layout/header'
import { Main } from '@/components/layout/main'
import { ProfileDropdown } from '@/components/profile-dropdown'
import { Search } from '@/components/search'
import { ThemeSwitch } from '@/components/theme-switch'

type ChatMessage = {
  id: string
  sender: 'user' | 'ai'
  text: string
}

const initialMessages: ChatMessage[] = [
  {
    id: 'welcome',
    sender: 'ai',
    text: 'Salut! Sunt asistentul tău Plăți AI. Întreabă-mă orice despre facturile, taxele sau plățile firmei — de exemplu „Cât am cheltuit la Dedeman luna asta?” sau „Cât plătesc la stat?”.',
  },
]

export function AiCopilot() {
  const [messages, setMessages] = useState<ChatMessage[]>(initialMessages)
  const [input, setInput] = useState('')
  const [isThinking, setIsThinking] = useState(false)
  const scrollRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    scrollRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, isThinking])

  async function handleSend() {
    const trimmed = input.trim()
    if (!trimmed || isThinking) return

    const userMessage: ChatMessage = {
      id: `user-${Date.now()}`,
      sender: 'user',
      text: trimmed,
    }
    setMessages((prev) => [...prev, userMessage])
    setInput('')
    setIsThinking(true)

    try {
      const { data } = await apiClient.post<{ raspuns: string }>('/api/v1/chat', {
        intrebare: trimmed,
      })
      setMessages((prev) => [
        ...prev,
        { id: `ai-${Date.now()}`, sender: 'ai', text: data.raspuns },
      ])
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          id: `ai-${Date.now()}`,
          sender: 'ai',
          text: 'Nu m-am putut conecta la backend. Verifică dacă serverul FastAPI rulează pe portul 8000 (run.bat).',
        },
      ])
    } finally {
      setIsThinking(false)
    }
  }

  function handleKeyDown(event: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      handleSend()
    }
  }

  return (
    <>
      <Header>
        <Search className='me-auto' />
        <ThemeSwitch />
        <ConfigDrawer />
        <ProfileDropdown />
      </Header>

      <Main fixed>
        <div className='mb-4 flex items-center gap-2'>
          <Sparkles className='size-6 text-primary' />
          <div>
            <h1 className='text-2xl font-bold tracking-tight'>AI Copilot</h1>
            <p className='text-muted-foreground'>
              Asistentul tău financiar — răspunde instant despre facturi, taxe
              și plăți.
            </p>
          </div>
        </div>

        <div className='flex h-full flex-1 flex-col overflow-hidden rounded-md border bg-card'>
          <ScrollArea className='flex-1 p-4'>
            <div className='flex flex-col gap-4'>
              {messages.map((message) => (
                <ChatBubble key={message.id} message={message} />
              ))}
              {isThinking && <ThinkingBubble />}
              <div ref={scrollRef} />
            </div>
          </ScrollArea>

          <div className='flex flex-none items-end gap-2 border-t p-3'>
            <textarea
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={handleKeyDown}
              placeholder='Scrie o întrebare despre finanțele firmei...'
              rows={1}
              className='max-h-32 flex-1 resize-none rounded-md border border-input bg-transparent px-3 py-2 text-sm focus-visible:ring-1 focus-visible:ring-ring focus-visible:outline-hidden'
            />
            <Button
              size='icon'
              onClick={handleSend}
              disabled={!input.trim() || isThinking}
            >
              <Send className='size-4' />
            </Button>
          </div>
        </div>
      </Main>
    </>
  )
}

function ChatBubble({ message }: { message: ChatMessage }) {
  const isUser = message.sender === 'user'
  return (
    <div className={cn('flex items-start gap-3', isUser && 'flex-row-reverse')}>
      <div
        className={cn(
          'flex size-8 flex-none items-center justify-center rounded-full',
          isUser
            ? 'bg-primary text-primary-foreground'
            : 'bg-muted text-foreground'
        )}
      >
        {isUser ? (
          <User className='size-4' />
        ) : (
          <Sparkles className='size-4' />
        )}
      </div>
      <div
        className={cn(
          'max-w-[75%] rounded-2xl px-4 py-2.5 text-sm wrap-break-word shadow-sm',
          isUser
            ? 'rounded-tr-sm bg-primary text-primary-foreground'
            : 'rounded-tl-sm bg-muted'
        )}
      >
        {message.text}
      </div>
    </div>
  )
}

function ThinkingBubble() {
  return (
    <div className='flex items-start gap-3'>
      <div className='flex size-8 flex-none items-center justify-center rounded-full bg-muted text-foreground'>
        <Sparkles className='size-4 animate-pulse' />
      </div>
      <div className='flex max-w-[75%] flex-col gap-2 rounded-2xl rounded-tl-sm bg-muted px-4 py-3'>
        <Skeleton className='h-3 w-40 animate-pulse' />
        <Skeleton className='h-3 w-56 animate-pulse' />
        <Skeleton className='h-3 w-32 animate-pulse' />
      </div>
    </div>
  )
}
