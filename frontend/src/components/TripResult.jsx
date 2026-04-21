import ReactMarkdown from 'react-markdown'
import styles from './TripResult.module.css'

export default function TripResult({ origin, destination, days, travelStyle, plan, onReset }) {
  return (
    <div className={styles.page}>
      {/* ── Header ────────────────────────────────────────────────── */}
      <div className={styles.hero}>
        <div className={styles.heroBadge}>{travelStyle}</div>
        <h1>{destination}</h1>
        <p>{origin && <span>{origin} → {destination} · </span>}{days}-day itinerary</p>
      </div>

      {/* ── Plan content ──────────────────────────────────────────── */}
      <div className={styles.content}>
        <div className={styles.card}>
          <ReactMarkdown
            components={{
              h1: ({children}) => <h2 className={styles.h2}>{children}</h2>,
              h2: ({children}) => <h2 className={styles.h2}>{children}</h2>,
              h3: ({children}) => <h3 className={styles.h3}>{children}</h3>,
              p:  ({children}) => <p  className={styles.p}>{children}</p>,
              ul: ({children}) => <ul className={styles.ul}>{children}</ul>,
              ol: ({children}) => <ol className={styles.ol}>{children}</ol>,
              li: ({children}) => <li className={styles.li}>{children}</li>,
              strong: ({children}) => <strong className={styles.strong}>{children}</strong>,
              hr: () => <hr className={styles.hr} />,
            }}
          >
            {plan}
          </ReactMarkdown>
        </div>

        <button className={styles.resetBtn} onClick={onReset}>
          ← Plan another trip
        </button>
      </div>
    </div>
  )
}
