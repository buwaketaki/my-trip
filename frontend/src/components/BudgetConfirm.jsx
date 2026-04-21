import { useState } from 'react'
import styles from './BudgetConfirm.module.css'

export default function BudgetConfirm({ message, onConfirm }) {
  const [reply, setReply] = useState('')

  // Split the raw interrupt message into a header and the detail body
  const lines  = message.split('\n')
  const header = lines[0]
  const body   = lines.slice(1).join('\n').trim()

  const submit = () => {
    const value = reply.trim() || 'yes'
    onConfirm(value)
  }

  return (
    <div className={styles.overlay}>
      <div className={styles.modal}>
        <div className={styles.icon}>💰</div>
        <h2 className={styles.title}>Confirm your budget</h2>

        <p className={styles.header}>{header}</p>

        {body && (
          <div className={styles.history}>
            <p className={styles.historyLabel}>Your past travel spending</p>
            <pre className={styles.historyBody}>{body}</pre>
          </div>
        )}

        <p className={styles.prompt}>
          Does this budget work for you? Type <strong>yes</strong> to proceed, or enter a preference
          like <em>"under $150/day"</em> or <em>"luxury"</em>.
        </p>

        <div className={styles.inputRow}>
          <input
            className={styles.input}
            placeholder='yes  /  under $150/day  /  luxury…'
            value={reply}
            onChange={e => setReply(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && submit()}
            autoFocus
          />
          <button className={styles.btn} onClick={submit}>
            Confirm →
          </button>
        </div>
      </div>
    </div>
  )
}
