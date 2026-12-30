import MemoryPanel from './MemoryPanel'
import React, { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { BookOpen, Flower2, Send, X } from 'lucide-react'
import './style.css'

type Message = { role: 'assistant' | 'user', content: string }

async function post(path: string, text?: string, character_id?: string) {
  const response = await fetch('/api/' + path, {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: text ? JSON.stringify({ text, character_id }) : undefined
  })
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const message = typeof body?.detail === 'string' ? body.detail : '请求失败，请重试。'
    throw new Error('HTTP ' + response.status + ' · ' + message)
  }
  return response.json()
}

function App() {
  const [character, setCharacter] = useState<{id: string, name: string, alias: string, portrait: string}>()
  const [messages, setMessages] = useState<Message[]>([])
  const [draft, setDraft] = useState('')
  const [demo, setDemo] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const log = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const day = new Date().toLocaleDateString('sv-SE')
    post('open?day=' + day).then(data => {
      setCharacter(data.character)
      document.title = data.character.name + ' · 花间絮语'
      document.body.style.setProperty('--portrait', 'url("' + data.character.portrait + '")')
      setMessages(data.messages)
      setDemo(data.demo)
    }).catch(() => setError('连接失败，请刷新页面重试。'))
  }, [])

  async function send(event: React.FormEvent) {
    event.preventDefault()
    if (busy || !draft.trim() || !messages.length) return
    setBusy(true)
    setError('')
    try {
      setMessages(await post('chat', draft.trim(), character?.id))
      setDraft('')
    } catch (reason) {
      setError(reason instanceof Error && reason.message.startsWith('HTTP ')
        ? reason.message : '预览连接中断，请刷新页面后重试。')
    } finally {
      setBusy(false)
    }
  }

  return <main className="flex flex-col justify-between min-h-dvh p-5 md:p-10">
    <header className="flex justify-between items-center">
      <div className="flex gap-1 sm:gap-3 items-center sm:text-xl sm:tracking-widest"><Flower2/>花间絮语</div>
      <nav className="flex items-center gap-2">
      {character && <MemoryPanel character={character}/>}
      <button className="flex gap-2 items-center rounded-full bg-white/85 px-3 py-3 text-sm" onClick={() => {
        log.current?.showModal()
        if (log.current) log.current.scrollTop = log.current.scrollHeight
      }}><BookOpen size={17}/>聊天记录</button>
      </nav>
    </header>
    <section className="mx-auto w-full max-w-4xl rounded-3xl bg-white/90 backdrop-blur-xl shadow-xl p-6 md:px-9">
      <div className="flex items-center gap-3">
        <h1 className="text-xl tracking-widest text-[#a04370]">{character?.name}</h1>
        <span className="italic tracking-widest text-[#ab6589]">{character?.alias}</span>
        {demo && <small className="ml-auto">模拟回复</small>}
      </div>
      <p aria-live="polite" className="my-4 min-h-12 max-h-[25dvh] overflow-auto text-lg whitespace-pre-wrap wrap-anywhere">
        {error || (busy ? '正在回复…' : messages.at(-1)?.content || '正在连接…')}
      </p>
      <form onSubmit={send} className="flex bg-white border border-pink-100 rounded-full p-1">
        <input className="min-w-0 flex-1 px-4 outline-none" aria-label="消息" placeholder="想和我说些什么呢？" value={draft} readOnly={busy}
          maxLength={2000} onChange={event => setDraft(event.target.value)}/>
        <button aria-label="发送" disabled={busy || !messages.length || !draft.trim()} className="bg-[#b04980] disabled:opacity-55 text-white rounded-full p-3"><Send size={19}/></button>
      </form>
    </section>
    <dialog ref={log} className="m-auto rounded-3xl w-[92%] max-w-lg max-h-[75dvh] px-6 pb-5 backdrop:bg-black/25">
      <div className="flex justify-between sticky top-0 bg-white py-5">聊天记录<button aria-label="关闭" onClick={() => log.current?.close()}><X/></button></div>
      {messages.map((message, index) => <p key={index} className="mb-5 whitespace-pre-wrap wrap-anywhere">
        <strong className="block text-pink-800">{message.role === 'user' ? '你' : character?.name}</strong>{message.content}
      </p>)}
    </dialog>
  </main>
}

createRoot(document.getElementById('root')!).render(<App/>)
