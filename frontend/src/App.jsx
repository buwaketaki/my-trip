import { useState, useRef } from 'react'
import PlannerForm  from './components/PlannerForm'
import LoadingState from './components/LoadingState'
import BudgetConfirm from './components/BudgetConfirm'
import TripResult   from './components/TripResult'

// App view states
const VIEW = { FORM: 'form', PLANNING: 'planning', DONE: 'done' }

export default function App() {
  const [view,        setView]        = useState(VIEW.FORM)
  const [tripDetails, setTripDetails] = useState(null)   // { destination, days, travelStyle }
  const [statusMsg,   setStatusMsg]   = useState('')
  const [interrupt,   setInterrupt]   = useState(null)   // { message, threadId }
  const [tripPlan,    setTripPlan]    = useState('')
  const [error,       setError]       = useState('')
  const threadId = useRef(null)

  // ── SSE streaming ──────────────────────────────────────────────────────────
  const streamFrom = async (url, body) => {
    setError('')
    try {
      const res = await fetch(url, {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify(body),
      })
      if (!res.ok) {
        setError('Something went wrong. Please try again.')
        setView(VIEW.FORM)
        return
      }

      const tid = res.headers.get('X-Thread-Id')
      if (tid) threadId.current = tid

      const reader  = res.body.getReader()
      const decoder = new TextDecoder()
      let   buffer  = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop()
        for (const line of lines) {
          if (!line.startsWith('data: ')) continue
          try { handleEvent(JSON.parse(line.slice(6))) } catch { /* skip malformed */ }
        }
      }
    } catch {
      setError('Connection error. Please try again.')
      setView(VIEW.FORM)
    }
  }

  const handleEvent = ev => {
    switch (ev.type) {
      case 'status':
        setStatusMsg(ev.message)
        break

      case 'interrupt':
        // Pause UI — show budget confirmation modal
        setInterrupt({ message: ev.message, threadId: ev.thread_id || threadId.current })
        break

      case 'final_answer':
        setTripPlan(ev.content)
        break

      case 'done':
        setInterrupt(null)
        setView(VIEW.DONE)
        break

      case 'error':
        setError(ev.message || 'An error occurred.')
        setView(VIEW.FORM)
        break
    }
  }

  // ── Handlers ───────────────────────────────────────────────────────────────
  const handleFormSubmit = ({ origin, destination, days, travelStyle, interests }) => {
    setTripDetails({ origin, destination, days, travelStyle })
    setStatusMsg('')
    setTripPlan('')
    setView(VIEW.PLANNING)

    const query = [
      `Plan a ${days}-day ${travelStyle.toLowerCase()} trip to ${destination}.`,
      `I am flying from ${origin}.`,
      interests ? `My interests include: ${interests}.` : '',
    ].filter(Boolean).join(' ')

    streamFrom('/api/chat', { message: query, thread_id: threadId.current || undefined })
  }

  const handleBudgetConfirm = reply => {
    setInterrupt(null)
    streamFrom(`/api/chat/${interrupt.threadId}/reply`, { reply })
  }

  const handleReset = () => {
    threadId.current = null
    setView(VIEW.FORM)
    setTripDetails(null)
    setStatusMsg('')
    setTripPlan('')
    setInterrupt(null)
    setError('')
  }

  // ── Render ─────────────────────────────────────────────────────────────────
  return (
    <>
      {view === VIEW.FORM && (
        <PlannerForm onSubmit={handleFormSubmit} error={error} />
      )}

      {view === VIEW.PLANNING && (
        <>
          <LoadingState
            origin={tripDetails?.origin}
            destination={tripDetails?.destination}
            days={tripDetails?.days}
            travelStyle={tripDetails?.travelStyle}
            statusMsg={statusMsg}
          />
          {/* Budget confirmation overlays the loading screen */}
          {interrupt && (
            <BudgetConfirm
              message={interrupt.message}
              onConfirm={handleBudgetConfirm}
            />
          )}
        </>
      )}

      {view === VIEW.DONE && (
        <TripResult
          origin={tripDetails?.origin}
          destination={tripDetails?.destination}
          days={tripDetails?.days}
          travelStyle={tripDetails?.travelStyle}
          plan={tripPlan}
          onReset={handleReset}
        />
      )}
    </>
  )
}
