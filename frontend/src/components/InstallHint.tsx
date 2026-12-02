import { useState } from 'react'
import { strings, type UiLang } from '../i18n'

const DISMISSED_KEY = 'rh.installHint.dismissed'

/** iPhone/iPad Safari never offers to install a site, so explain the two taps.
 *  Hidden once the app is installed (standalone) or after the student dismisses it. */
function shouldShow(): boolean {
  if (typeof window === 'undefined') return false
  const ua = navigator.userAgent
  // iPadOS reports a Mac user agent, so also check for a touch screen.
  const isIos = /iPhone|iPad|iPod/.test(ua) || (ua.includes('Macintosh') && navigator.maxTouchPoints > 1)
  const standalone =
    window.matchMedia('(display-mode: standalone)').matches ||
    (navigator as Navigator & { standalone?: boolean }).standalone === true
  return isIos && !standalone && localStorage.getItem(DISMISSED_KEY) !== '1'
}

function ShareIcon() {
  // The iOS share symbol: a box with an arrow pointing up.
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" className="inline size-[1.1em] -translate-y-px align-middle" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 3v12M8 7l4-4 4 4" />
      <path d="M6 11H5a1 1 0 0 0-1 1v8a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-8a1 1 0 0 0-1-1h-1" />
    </svg>
  )
}

export function InstallHint({ lang }: { lang: UiLang }) {
  const t = strings[lang]
  const [visible, setVisible] = useState(shouldShow)
  if (!visible) return null

  const dismiss = () => {
    localStorage.setItem(DISMISSED_KEY, '1')
    setVisible(false)
  }

  return (
    <aside aria-label={t.installTitle} className="flex items-start gap-3 rounded-xl bg-white p-4 ring-1 ring-rule">
      <img src="/icons/apple-touch-icon-180.png" alt="" className="size-10 shrink-0 rounded-[10px]" />
      <div className="min-w-0 flex-1 text-[0.95rem] text-ink">
        <p className="font-semibold">{t.installTitle}</p>
        <p className="mt-0.5 text-slate">
          {t.installStepsBefore} <ShareIcon /> {t.installStepsAfter}
        </p>
      </div>
      <button type="button" onClick={dismiss} className="shrink-0 rounded-md px-2 py-1 text-sm font-medium text-majorelle hover:bg-majorelle/5">
        {t.installDismiss}
      </button>
    </aside>
  )
}
