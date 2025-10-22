import React, { useState } from 'react'

// @ts-ignore: import.meta.env not typed in this environment
const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

type ChatMessage = { role: 'user' | 'assistant', content: string }

export default function App() {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function sendMessage() {
    const text = input.trim()
    if (!text) return
    setError(null)
    setLoading(true)
    setMessages(prev => [...prev, { role: 'user', content: text }])
    setInput('')
    try {
      const res = await fetch(`${API_BASE}/api/chat/ask`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text })
      })
      if (!res.ok) {
        const err = await res.json().catch(() => ({}))
        throw new Error(err.detail || `HTTP ${res.status}`)
      }
      const data = await res.json()
      const reply = data.answer || 'Sem resposta.'
      setMessages(prev => [...prev, { role: 'assistant', content: reply }])
    } catch (e: any) {
      setError(e.message || 'Erro ao contactar o backend')
    } finally {
      setLoading(false)
    }
  }

  function onKeyDown(e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      sendMessage()
    }
  }

  return (
    <div style={{ maxWidth: 720, margin: '0 auto', padding: 16, fontFamily: 'system-ui, -apple-system, Segoe UI, Roboto, sans-serif' }}>
      <h1>SurfForecast Chat</h1>
      <p style={{ color: '#666' }}>Pergunte sobre surf. Ex.: "Como está Carcavelos amanhã às 9h?"</p>

      <div style={{ border: '1px solid #ddd', borderRadius: 8, padding: 12, minHeight: 300, marginTop: 12 }}>
        {messages.length === 0 && <div style={{ color: '#888' }}>Sem mensagens ainda.</div>}
        {messages.map((m, idx) => (
          <div key={idx} style={{ margin: '8px 0', whiteSpace: 'pre-wrap' }}>
            <strong>{m.role === 'user' ? 'Você:' : 'Assistente:'}</strong> {m.content}
          </div>
        ))}
        {loading && <div style={{ color: '#888' }}>Pensando...</div>}
      </div>

      <div style={{ display: 'flex', gap: 8, marginTop: 12 }}>
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={onKeyDown}
          placeholder="Digite sua pergunta..."
          style={{ flex: 1, padding: 10, borderRadius: 6, border: '1px solid #ccc' }}
        />
        <button onClick={sendMessage} disabled={loading} style={{ padding: '10px 16px', borderRadius: 6, border: '1px solid #222', background: '#222', color: '#fff' }}>
          Enviar
        </button>
      </div>

      {error && <div style={{ marginTop: 8, color: 'crimson' }}>Erro: {error}</div>}
    </div>
  )
}