import { useState } from 'react'
import axios from 'axios'

const API_BASE: string = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

const SCENARIOS = [
  { id: 'volt_typhoon',  label: '⚡ Volt Typhoon — vLLM RCE',      color: 'text-red-400'    },
  { id: 'gpu_rowhammer', label: '💥 GPU Rowhammer Attack',           color: 'text-orange-400' },
  { id: 'cryptojacking', label: '⛏️ Cryptojacking via GPU RCE',      color: 'text-yellow-400' },
  { id: 'false_positive',label: '✅ False Positive (output noise)',   color: 'text-green-400'  },
]

export function AlertTrigger() {
  const [selected, setSelected] = useState('volt_typhoon')
  const [status, setStatus] = useState<'idle' | 'firing' | 'ok' | 'error'>('idle')
  const [open, setOpen] = useState(false)

  const [errorMsg, setErrorMsg] = useState('')

  const fire = async () => {
    setStatus('firing')
    setErrorMsg('')
    try {
      await axios.post(`${API_BASE}/trigger`, { scenario: selected })
      setStatus('ok')
      setOpen(false)
      setTimeout(() => setStatus('idle'), 3000)
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })
        ?.response?.data?.detail || String(err)
      setErrorMsg(msg)
      setStatus('error')
      setTimeout(() => setStatus('idle'), 5000)
    }
  }

  const scenario = SCENARIOS.find(s => s.id === selected)!

  return (
    <div className="relative">
      <button
        onClick={() => setOpen(o => !o)}
        className="flex items-center gap-2 bg-gray-800 hover:bg-gray-700 border border-gray-600 text-white text-xs font-bold px-3 py-2 rounded transition-colors"
      >
        🚨 Fire Alert
        <span className="text-gray-400">{open ? '▲' : '▼'}</span>
      </button>

      {open && (
        <div className="absolute right-0 top-10 z-50 w-72 bg-gray-900 border border-gray-700 rounded-lg shadow-2xl p-3">
          <div className="text-gray-400 text-xs mb-2 font-bold tracking-wider uppercase">Select Scenario</div>
          <div className="space-y-1 mb-3">
            {SCENARIOS.map(s => (
              <label key={s.id} className="flex items-center gap-2 cursor-pointer p-2 rounded hover:bg-gray-800">
                <input
                  type="radio"
                  name="scenario"
                  value={s.id}
                  checked={selected === s.id}
                  onChange={() => setSelected(s.id)}
                  className="accent-blue-500"
                />
                <span className={`text-xs ${s.color}`}>{s.label}</span>
              </label>
            ))}
          </div>
          <button
            onClick={fire}
            disabled={status === 'firing'}
            className="w-full bg-red-700 hover:bg-red-600 disabled:bg-gray-700 text-white text-sm font-bold py-2 rounded transition-colors"
          >
            {status === 'firing' ? '⏳ Sending to Band…' :
             status === 'ok'     ? '✅ Alert Fired!' :
             status === 'error'  ? '❌ Failed — check .env' :
             `🚀 Fire: ${scenario.label.split('—')[0].trim()}`}
          </button>
          {errorMsg && (
            <div className="mt-2 text-red-400 text-xs bg-red-950 border border-red-800 rounded p-2 break-words">
              {errorMsg}
            </div>
          )}
          <div className="text-gray-600 text-xs mt-2 text-center">
            Requires BAND_HUMAN_API_KEY in .env
          </div>
        </div>
      )}
    </div>
  )
}
