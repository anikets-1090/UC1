import { useState } from 'react'
import { ChatMessage } from './components/ChatMessage'





function App() {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: 'Ask about medicine stock, expiry dates, or inventory bills.',
    },
  ])
  const [input, setInput] = useState('')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')

  async function handleSubmit(event) {
    event.preventDefault()
    const message = input.trim()
    if (!message || pending) return

    setMessages((current) => [
      ...current,
      { role: 'user', content: message },
      { role: 'assistant', content: '' },
    ])
    setInput('')
    setError('')
    setPending(true)

    let answer = ''
    let displayedAnswer = ''
    let animationFrame = null
    let reader

    function flushAnswer() {
      if (animationFrame !== null) {
        cancelAnimationFrame(animationFrame)
        animationFrame = null
      }
      if (displayedAnswer === answer) return

      displayedAnswer = answer
      setMessages((current) => {
        const lastIndex = current.length - 1
        const lastMessage = current[lastIndex]
        if (lastMessage?.role !== 'assistant') return current

        return [
          ...current.slice(0, lastIndex),
          { ...lastMessage, content: displayedAnswer },
        ]
      })
    }

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'text/event-stream',
        },
        body: JSON.stringify({ message }),
      })

      if (!response.ok) {
        const data = await response.json().catch(() => ({}))
        throw new Error(data.detail || 'The assistant could not process your request.')
      }

      if (!response.body) {
        throw new Error('Streaming is not supported by this browser.')
      }

      reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      function handleEvent(eventText) {
        const data = eventText
          .split('\n')
          .map((line) => line.replace(/\r$/, ''))
          .filter((line) => line.startsWith('data:'))
          .map((line) => line.slice(5).trimStart())
          .join('\n')

        if (!data || data === '[DONE]') return

        const eventData = JSON.parse(data)
        if (eventData.error) throw new Error(eventData.error)

        if (typeof eventData.token === 'string') {
          answer += eventData.token
          if (animationFrame === null) {
            animationFrame = requestAnimationFrame(flushAnswer)
          }
        }
      }

      while (true) {
        const { done, value } = await reader.read()
        buffer += decoder.decode(value, { stream: !done })

        let boundary = buffer.indexOf('\n\n')
        while (boundary !== -1) {
          handleEvent(buffer.slice(0, boundary))
          buffer = buffer.slice(boundary + 2)
          boundary = buffer.indexOf('\n\n')
        }

        if (done) break
      }

      if (buffer.trim()) handleEvent(buffer)
      flushAnswer()
      if (!answer) throw new Error('The assistant returned an empty response.')
    } catch (requestError) {
      if (reader) await reader.cancel().catch(() => {})
      flushAnswer()
      setMessages((current) => {
        const lastMessage = current[current.length - 1]
        return !answer && lastMessage?.role === 'assistant'
          ? current.slice(0, -1)
          : current
      })
      setError(requestError.message || 'Unable to connect to the assistant.')
    } finally {
      setPending(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 bg-[url('/dot-grid-light.png')] bg-repeat">
      <main className="mx-auto flex min-h-screen max-w-5xl flex-col px-4 py-6 sm:px-8 sm:py-8">
        <header className="mb-6 flex items-center gap-3">
          <div>
            <h1 className="text-lg font-semibold tracking-tight text-slate-950">
              PharmaAssist
            </h1>
            <p className="text-sm text-slate-500">Your inventory assistant</p>
          </div>
          <span className="ml-auto rounded-full border border-emerald-200 bg-white/80 px-3 py-1 text-xs font-medium text-emerald-800">
            Inventory AI
          </span>
        </header>

        <section className="flex min-h-[65vh] flex-1 flex-col overflow-hidden rounded-3xl border border-slate-200/80 bg-white/95 shadow-xl shadow-slate-900/5 backdrop-blur">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4 sm:px-7">
            <div>
              <h2 className="font-semibold text-slate-900">Inventory chat</h2>
            </div>
            <span className="flex items-center gap-2 text-xs text-slate-500">
              <span className="size-2 rounded-full bg-emerald-500" />
              Ready
            </span>
          </div>

          <div className="flex flex-1 flex-col gap-6 overflow-y-auto p-4 sm:p-7" role="log" aria-live="polite">
            {messages.map((message, index) => (
              <ChatMessage
                key={`${message.role}-${index}`}
                message={message}
              />
            ))}
          </div>

          {error && (
            <p className="mx-5 mb-3 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700 sm:mx-7" role="alert">
              {error}
            </p>
          )}

          <form
            className="flex items-center gap-3 border-t border-slate-100 p-4 sm:px-7 sm:py-5"
            onSubmit={handleSubmit}
          >
            <label className="sr-only" htmlFor="question">
              Ask PharmaAssist
            </label>
            <input
              id="question"
              className="min-w-0 flex-1 rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-violet-400 focus:bg-white focus:ring-4 focus:ring-violet-100 disabled:opacity-60"
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder="Ask about your medicine inventory..."
              maxLength={4000}
              disabled={pending}
            />
            <button
              className="rounded-xl bg-violet-700 px-5 py-3 text-sm font-semibold text-white transition hover:bg-violet-800 disabled:cursor-not-allowed disabled:opacity-50"
              type="submit"
              disabled={pending || !input.trim()}
            >
              {pending ? 'Sending…' : 'Send'}
            </button>
          </form>
        
        </section>
      </main>
    </div>
  )
}

export default App
