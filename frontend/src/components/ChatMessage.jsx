import { memo } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

const markdownPlugins = [remarkGfm]

export const ChatMessage = memo(function ChatMessage({ message }) {
  return (
    <article
      className={`flex gap-3 ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
    >
      {message.role === 'assistant' && (
        <div className="mt-1 grid size-8 shrink-0 place-items-center rounded-xl bg-violet-100 text-sm font-bold text-violet-800">
          P
        </div>
      )}
      <div
        className={
          message.role === 'user'
            ? 'max-w-[85%] rounded-2xl rounded-br-md bg-violet-700 px-4 py-3 text-white shadow-sm sm:max-w-[75%]'
            : 'max-w-[90%] rounded-2xl rounded-bl-md border border-slate-100 bg-slate-50 px-4 py-3 text-slate-700 sm:max-w-[80%]'
        }
      >
        {message.role === 'assistant' ? (
          message.content ? (
            <div className="prose prose-sm max-w-none prose-headings:font-semibold prose-headings:text-slate-950 prose-p:leading-7 prose-li:my-1 prose-a:text-violet-700 prose-pre:rounded-xl prose-pre:bg-slate-950 prose-pre:text-slate-100">
              <ReactMarkdown remarkPlugins={markdownPlugins}>
                {message.content}
              </ReactMarkdown>
            </div>
          ) : (
            <p className="animate-pulse text-sm text-slate-500">Thinking…</p>
          )
        ) : (
          <p className="whitespace-pre-wrap text-sm leading-6">
            {message.content}
          </p>
        )}
      </div>
    </article>
  )
})