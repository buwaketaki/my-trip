import { useState } from 'react'
import styles from './PlannerForm.module.css'

const STYLES = ['Budget', 'Mid-range', 'Luxury']

export default function PlannerForm({ onSubmit }) {
  const [origin,       setOrigin]       = useState('')
  const [destination,  setDestination]  = useState('')
  const [days,         setDays]         = useState(5)
  const [travelStyle,  setTravelStyle]  = useState('Mid-range')
  const [interests,    setInterests]    = useState('')

  const handleSubmit = e => {
    e.preventDefault()
    if (!origin.trim() || !destination.trim()) return
    onSubmit({ origin: origin.trim(), destination: destination.trim(), days, travelStyle, interests: interests.trim() })
  }

  return (
    <div className={styles.page}>
      {/* ── Hero ─────────────────────────────────────────────────── */}
      <div className={styles.hero}>
        <h1>Where do you want to go?</h1>
        <p>Your AI travel team plans the perfect trip using your personal travel history.</p>
      </div>

      {/* ── Form card ────────────────────────────────────────────── */}
      <div className={styles.cardWrap}>
        <form className={styles.card} onSubmit={handleSubmit}>

          <div className={styles.row}>
            <div className={styles.field}>
              <label>Flying from</label>
              <div className={styles.inputWrap}>
                <span className={styles.inputIcon}>🛫</span>
                <input
                  type="text"
                  placeholder="e.g. New York, SFO…"
                  value={origin}
                  onChange={e => setOrigin(e.target.value)}
                  required
                  autoFocus
                />
              </div>
            </div>

            <div className={styles.field}>
              <label>Destination</label>
              <div className={styles.inputWrap}>
                <span className={styles.inputIcon}>🛬</span>
                <input
                  type="text"
                  placeholder="e.g. Hawaii, Chicago, Sedona…"
                  value={destination}
                  onChange={e => setDestination(e.target.value)}
                  required
                />
              </div>
            </div>
          </div>

          <div className={styles.row}>
            <div className={styles.field}>
              <label>Number of days</label>
              <div className={styles.inputWrap}>
                <span className={styles.inputIcon}>📅</span>
                <input
                  type="number"
                  min={1} max={30}
                  value={days}
                  onChange={e => setDays(Number(e.target.value))}
                />
              </div>
            </div>

            <div className={styles.field}>
              <label>Travel style</label>
              <div className={styles.styleGroup}>
                {STYLES.map(s => (
                  <button
                    key={s}
                    type="button"
                    className={`${styles.styleBtn} ${travelStyle === s ? styles.styleBtnActive : ''}`}
                    onClick={() => setTravelStyle(s)}
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div className={styles.field}>
            <label>Interests <span className={styles.optional}>(optional)</span></label>
            <div className={styles.inputWrap}>
              <span className={styles.inputIcon}>🎯</span>
              <input
                type="text"
                placeholder="e.g. hiking, food, history, family-friendly…"
                value={interests}
                onChange={e => setInterests(e.target.value)}
              />
            </div>
          </div>

          <button type="submit" className={styles.cta}>
            Plan my trip ✈️
          </button>
        </form>

        {/* ── Quick destinations ────────────────────────────────── */}
        <div className={styles.quickWrap}>
          <p className={styles.quickLabel}>Your past destinations</p>
          <div className={styles.quickRow}>
            {['Hawaii', 'Chicago', 'Yellowstone', 'Sedona', 'Oregon'].map(d => (
              <button key={d} className={styles.quickBtn}
                      onClick={() => setDestination(d)}>
                {d}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
