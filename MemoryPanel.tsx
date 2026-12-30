import React, { useEffect, useRef, useState } from 'react'
import { Heart, RefreshCw, Trash2, X } from 'lucide-react'

type Character = { id: string, name: string }
type Memory = {
  id: number
  content: string
  category: 'personal' | 'shared'
  created_at: string
  importance: number
}
type Profile = { nickname: string | null, interests: string[], preferences: string[] }
type Summary = {
  latest: { summary: string, created_at: string } | null
  pending_turns: number
  batch_size: number
  demo: boolean
  job: { state: 'running' | 'done' | 'retry' | 'failed', error: string | null } | null
}
const categories = { personal: '个人记忆', shared: '共同记忆' }
const states = { running: '正在总结', retry: '等待重试', failed: '总结失败', done: '已完成' }
const tabs = ['长期记忆', '我的资料', '对话摘要']

function localTime(value: string) {
  return new Date(value + 'Z').toLocaleString('zh-CN', {dateStyle: 'medium', timeStyle: 'short'})
}

function request(character: Character, path: string, method: 'DELETE'): Promise<void>
function request<T>(character: Character, path: string, method?: 'GET' | 'PUT', data?: Profile): Promise<T>
async function request(character: Character, path: string, method = 'GET', data?: Profile) {
  const response = await fetch('/api/' + path, {
    method,
    headers: {'X-Character-Id': character.id, 'Content-Type': 'application/json'},
    body: data && JSON.stringify(data)
  })
  if (response.status === 409) throw Error('角色已切换，请刷新页面。')
  if (response.status === 422) throw Error('每项最多 100 个字符，请检查输入。')
  if (!response.ok) throw Error('请求失败，请重试。')
  return response.status === 204 ? undefined : response.json()
}

function PanelContent({character, close}: {character: Character, close: () => void}) {
  const [tab, setTab] = useState(0)
  const [filter, setFilter] = useState('all')
  const [items, setItems] = useState<Memory[]>([])
  const [profile, setProfile] = useState<Profile>({nickname: '', interests: [], preferences: []})
  const [summary, setSummary] = useState<Summary>()
  const [confirm, setConfirm] = useState<number>()
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState('')
  const [version, setVersion] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    setNotice('')
    setConfirm(undefined)
    async function load() {
      if (tab === 0) {
        const list = await request<Memory[]>(character, 'memories')
        if (active) setItems(list)
      } else if (tab === 1) {
        const data = await request<Profile | null>(character, 'profile')
        if (active) setProfile(data ?? {nickname: '', interests: [], preferences: []})
      } else {
        const data = await request<Summary>(character, 'summary')
        if (active) setSummary(data)
      }
    }
    load().catch(reason => {
      if (active) setError(reason.message)
    }).finally(() => {
      if (active) setLoading(false)
    })
    return () => { active = false }
  }, [tab, character, version])

  async function mutate(action: () => Promise<void>) {
    setBusy(true)
    setNotice('')
    try {
      await action()
    } catch (reason) {
      setNotice(reason instanceof Error ? reason.message : '操作失败，请重试。')
    } finally {
      setBusy(false)
    }
  }

  function remove(id: number) {
    return mutate(async () => {
      await request(character, 'memories/' + id, 'DELETE')
      setItems(current => current.filter(item => item.id !== id))
      setConfirm(undefined)
      setNotice('已删除这条记忆')
    })
  }

  function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const lines = (key: string) => String(form.get(key)).split('\n').map(s => s.trim()).filter(Boolean)
    const data = {
      nickname: String(form.get('nickname')).trim() || null,
      interests: lines('interests'), preferences: lines('preferences')
    }
    return mutate(async () => {
      setProfile(await request<Profile>(character, 'profile', 'PUT', data))
      setNotice('资料已保存')
    })
  }

  const visible = items.filter(item => filter === 'all' || item.category === filter)
  return <>
    <div className="flex items-center justify-between mb-5">
      <h2 className="flex gap-2 items-center text-xl"><Heart size={21}/>{character.name}的记忆</h2>
      <button aria-label="关闭记忆" onClick={close}><X/></button>
    </div>
    <nav className="grid grid-cols-3 border-b border-pink-100">
      {tabs.map((title, i) => <button key={title} disabled={busy} aria-pressed={tab === i}
        onClick={() => { if (i !== tab) { setLoading(true); setTab(i) } }} className="py-3 border-b-2 border-transparent aria-pressed:border-[#ab477a] aria-pressed:text-[#a04370]">{title}</button>)}
    </nav>
    <div key={tab} className="overflow-y-auto flex-1 pt-5 wrap-anywhere">
      {loading ? '正在读取…' : error ? <p role="alert">{error} <button onClick={() => setVersion(version+1)}>重新加载</button></p> :
        tab === 0 ? <>
          <div className="flex gap-2 mb-4">
            {Object.entries({all: '全部', ...categories}).map(([key, name]) =>
              <button key={key} disabled={busy} aria-pressed={filter === key}
                className="px-3 py-2 text-sm rounded-full bg-white aria-pressed:bg-[#a04370] aria-pressed:text-white"
                onClick={() => {setFilter(key); setConfirm(undefined); setNotice('')}}>{name}</button>)}
          </div>
          {!visible.length && <p className="text-center py-12">这里还没有记忆</p>}
          {visible.map(item => <article key={item.id} className="mb-3 p-4 bg-white border border-pink-100 rounded-2xl">
            <div className="flex items-center justify-between text-sm text-[#8e5272]">
              {categories[item.category]} · {localTime(item.created_at)}
              <button className="p-2" disabled={busy} aria-label="删除记忆" onClick={() => {setConfirm(item.id); setNotice('')}}><Trash2 size={17}/></button>
            </div>
            <p className="my-2 whitespace-pre-wrap">{item.content}</p>
            <small>重要程度 {item.importance} / 5</small>
            {confirm === item.id && <div className="mt-3 border-t border-pink-100 pt-3 text-sm">
              删除这条长期记忆？聊天记录和已有摘要中仍可能提到它。
              <div className="mt-3 flex justify-end gap-5">
                <button disabled={busy} onClick={() => setConfirm(undefined)}>取消</button>
                <button disabled={busy} className="primary" onClick={() => remove(item.id)}>确认删除</button>
              </div>
            </div>}
          </article>)}
        </> : tab === 1 ? <form onSubmit={save} className="grid gap-4">
          <label>昵称<input name="nickname" maxLength={100} defaultValue={profile.nickname ?? ''}/></label>
          <label>兴趣（每行一项）<textarea name="interests" rows={3} defaultValue={profile.interests.join('\n')}/></label>
          <label>偏好（每行一项）<textarea name="preferences" rows={3} defaultValue={profile.preferences.join('\n')}/></label>
          <button disabled={busy} className="primary justify-self-end">保存资料</button>
        </form> : summary && <>
          <div className="flex justify-between items-center">
            {summary.demo ? '模拟模式' : summary.job ? states[summary.job.state] : '等待总结'}
            <button className="p-2" aria-label="刷新摘要" onClick={() => setVersion(version+1)}><RefreshCw size={18}/></button>
          </div>
          <p className="text-sm mb-5">每 {summary.batch_size} 轮总结一次 · 待处理 {summary.pending_turns} 轮</p>
          {summary.job?.error && <p role="alert">{summary.job.error}</p>}
          {summary.latest ? <article className="rounded-2xl bg-white p-4">
            <small>{localTime(summary.latest.created_at)}</small>
            <p className="mt-2 leading-7 whitespace-pre-wrap">{summary.latest.summary}</p>
          </article> : '还没有生成摘要'}
        </>}
    </div>
    <p role="status" className="text-sm text-[#983859] mt-2">{notice}</p>
  </>
}

export default function MemoryPanel({character}: {character: Character}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [open, setOpen] = useState(false)
  return <>
    <button className="flex gap-2 items-center rounded-full bg-white/85 px-3 py-3 text-sm"
      onClick={() => {setOpen(true); dialog.current?.showModal()}}><Heart size={17}/>记忆</button>
    <dialog ref={dialog} aria-label="记忆管理" onClose={() => setOpen(false)}
      className="memory m-auto rounded-3xl w-[94%] max-w-xl h-[min(80dvh,680px)] p-5 sm:p-7 open:flex flex-col bg-[#fff8fb] text-[#503447] backdrop:bg-[#35172c]/35 backdrop:backdrop-blur-sm">
      {open && <PanelContent character={character} close={() => dialog.current?.close()}/>}
    </dialog>
  </>
}
