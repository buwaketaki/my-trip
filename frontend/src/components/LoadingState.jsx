import styles from './LoadingState.module.css'

// Steps shown in order as the agents run.
// These are user-friendly descriptions — no agent names.
const STEPS = [
  'Searching your travel history…',
  'Researching your destination…',
  'Analysing costs and flights…',
  'Writing your itinerary…',
]

export default function LoadingState({ destination, days, travelStyle, statusMsg }) {
  const activeStep = STEPS.findIndex(s => s === statusMsg)

  return (
    <div className={styles.page}>
      <div className={styles.card}>
        <div className={styles.spinner} />
        <h2 className={styles.heading}>
          Planning your {days}-day {travelStyle.toLowerCase()} trip to {destination}
        </h2>
        <p className={styles.current}>{statusMsg || 'Getting started…'}</p>

        <div className={styles.steps}>
          {STEPS.map((step, i) => {
            const done    = activeStep > i
            const active  = activeStep === i
            return (
              <div key={step} className={`${styles.step} ${done ? styles.done : ''} ${active ? styles.active : ''}`}>
                <div className={styles.dot}>
                  {done ? '✓' : i + 1}
                </div>
                <span>{step}</span>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
