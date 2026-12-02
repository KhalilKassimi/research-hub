import { useEffect, useState } from 'react'
import { strings, type UiLang } from '../i18n'

const DISMISSED_KEY = 'rh.installHint.dismissed'

/** Chrome / Edge / Samsung Internet on Android fire this when the site can be installed. */
interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>
}

// Captured at module load: the event can fire before the component mounts.
let deferredPrompt: BeforeInstallPromptEvent | null = null
const listeners = new Set<() => void>()
if (typeof window !== 'undefined') {
  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault() // we show our own install card instead of Chrome's mini-infobar
    deferredPrompt = e as BeforeInstallPromptEvent
    listeners.forEach((l) => l())
  })
  window.addEventListener('appinstalled', () => {
    deferredPrompt = null
    localStorage.setItem(DISMISSED_KEY, '1')
    listeners.forEach((l) => l())
  })
}

type Platform = 'ios' | 'android' | 'other'

function platform(): Platform {
  const ua = navigator.userAgent
  // iPadOS reports a Mac user agent, so also check for a touch screen.
  if (/iPhone|iPad|iPod/.test(ua) || (ua.includes('Macintosh') && navigator.maxTouchPoints > 1)) return 'ios'
  if (/Android/i.test(ua)) return 'android'
  return 'other'
}

function isInstalled(): boolean {
  return (
    window.matchMedia('(display-mode: standalone)').matches ||
    (navigator as Navigator & { standalone?: boolean }).standalone === true
  )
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

/** Invites phone users to install the app:
 *  - Android with an install prompt available: an "Installer" button (one tap).
 *  - Android without it (e.g. Firefox): where to find "Install" in the browser menu.
 *  - iPhone/iPad: Safari never offers to install, so explain Share > Add to Home Screen.
 *  Hidden on computers, once installed, or after the student dismisses it. */
export function InstallHint({ lang }: { lang: UiLang }) {
  const t = strings[lang]
  const [, rerender] = useState(0)
  const [dismissed, setDismissed] = useState(() => localStorage.getItem(DISMISSED_KEY) === '1')

  useEffect(() => {
    const l = () => rerender((n) => n + 1)
    listeners.add(l)
    return () => {
      listeners.delete(l)
    }
  }, [])

  const os = platform()
  if (dismissed || isInstalled() || os === 'other') return null

  const dismiss = () => {
    localStorage.setItem(DISMISSED_KEY, '1')
    setDismissed(true)
  }

  const install = async () => {
    const prompt = deferredPrompt
    if (!prompt) return
    await prompt.prompt()
    const { outcome } = await prompt.userChoice
    deferredPrompt = null // a prompt can only be used once
    if (outcome === 'accepted') dismiss()
    else rerender((n) => n + 1)
  }

  const canPrompt = os === 'android' && deferredPrompt !== null

  return (
    <aside aria-label={os === 'ios' ? t.installTitle : t.installTitleAndroid} className="flex items-start gap-3 rounded-xl bg-white p-4 ring-1 ring-rule">
      <img src="/icons/apple-touch-icon-180.png" alt="" className="size-10 shrink-0 rounded-[10px]" />
      <div className="min-w-0 flex-1 text-[0.95rem] text-ink">
        <p className="font-semibold">{os === 'ios' ? t.installTitle : t.installTitleAndroid}</p>
        {os === 'ios' && (
          <p className="mt-0.5 text-slate">
            {t.installStepsBefore} <ShareIcon /> {t.installStepsAfter}
          </p>
        )}
        {os === 'android' && !canPrompt && <p className="mt-0.5 text-slate">{t.installAndroidManual}</p>}
        {canPrompt && (
          <>
            <p className="mt-0.5 text-slate">{t.installAndroidPitch}</p>
            <button
              type="button"
              onClick={() => void install()}
              className="mt-2.5 rounded-lg bg-majorelle px-4 py-2 text-sm font-semibold text-white hover:bg-majorelle-deep"
            >
              {t.installButton}
            </button>
          </>
        )}
      </div>
      <button type="button" onClick={dismiss} className="shrink-0 rounded-md px-2 py-1 text-sm font-medium text-majorelle hover:bg-majorelle/5">
        {canPrompt ? t.installLater : t.installDismiss}
      </button>
    </aside>
  )
}
