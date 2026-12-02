import { useCallback, useEffect, useRef, useState, type FormEvent, type RefObject } from 'react'
import { ApiError, searchPapers, type SearchResponse } from './api'
import { ResultItem } from './components/ResultItem'
import { InstallHint } from './components/InstallHint'
import { SavedList } from './components/SavedList'
import { SynthesisPanel } from './components/SynthesisPanel'
import { useSavedPapers } from './lib/saved'
import { ACTIVE_SOURCES, sourceName, strings, type UiLang } from './i18n'

type State =
  | { kind: 'idle' }
  | { kind: 'loading'; query: string }
  | { kind: 'done'; data: SearchResponse }
  | { kind: 'error'; query: string; reason: 'network' | 'http' }

const LANG_KEY = 'rh.lang'

function initialLang(): UiLang {
  const saved = localStorage.getItem(LANG_KEY)
  return saved === 'en' || saved === 'fr' ? saved : 'fr'
}

const queryFromUrl = () => new URLSearchParams(window.location.search).get('q')?.trim() ?? ''

export default function App() {
  const [lang, setLang] = useState<UiLang>(initialLang)
  const [input, setInput] = useState(queryFromUrl)
  const [state, setState] = useState<State>({ kind: 'idle' })
  const [view, setView] = useState<'search' | 'list'>('search')
  const { saved } = useSavedPapers()
  const abortRef = useRef<AbortController | null>(null)
  const resultsRef = useRef<HTMLHeadingElement>(null)
  const t = strings[lang]

  useEffect(() => {
    document.documentElement.lang = lang
    localStorage.setItem(LANG_KEY, lang)
  }, [lang])

  const run = useCallback(
    async (q: string) => {
      abortRef.current?.abort()
      if (!q) {
        setState({ kind: 'idle' })
        return
      }
      const ctrl = new AbortController()
      abortRef.current = ctrl
      setState({ kind: 'loading', query: q })
      try {
        const data = await searchPapers(q, lang, ctrl.signal)
        setState({ kind: 'done', data })
        requestAnimationFrame(() => resultsRef.current?.focus({ preventScroll: true }))
      } catch (err) {
        if ((err as Error).name === 'AbortError') return
        setState({ kind: 'error', query: q, reason: err instanceof ApiError ? err.kind : 'network' })
      }
    },
    [lang],
  )

  // Search only on submit / URL change, never per keystroke.
  useEffect(() => {
    const onPop = () => {
      const q = queryFromUrl()
      setInput(q)
      void run(q)
    }
    window.addEventListener('popstate', onPop)
    const q = queryFromUrl()
    if (q) void run(q)
    return () => window.removeEventListener('popstate', onPop)
  }, [])

  const submit = (q: string) => {
    const query = q.trim()
    if (query.length < 2) return
    setInput(query)
    setView('search')
    const url = new URL(window.location.href)
    url.searchParams.set('q', query)
    window.history.pushState(null, '', url)
    void run(query)
  }

  const onSubmit = (e: FormEvent) => {
    e.preventDefault()
    submit(input)
  }

  const loading = state.kind === 'loading'

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="bg-majorelle text-white">
        <div className="mx-auto w-full max-w-3xl px-5 pt-[max(1.25rem,env(safe-area-inset-top))] pb-10 sm:px-8 sm:pb-14">
          <div className="flex items-center justify-between">
            <a href="/" className="flex items-center gap-2 text-[0.95rem] font-semibold tracking-tight">
              <img src="/favicon.svg" alt="" className="size-6 rounded-md ring-1 ring-white/30" />
              {t.brand}
            </a>
            <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setView(view === 'list' ? 'search' : 'list')}
              aria-pressed={view === 'list'}
              aria-label={t.myListCount(saved.length)}
              className="flex items-center gap-1.5 rounded-full px-3 py-1 text-sm font-medium text-white ring-1 ring-white/35 hover:bg-white/10 aria-pressed:bg-white aria-pressed:text-majorelle-deep"
            >
              {t.myList}
              <span className="min-w-5 rounded-full bg-saffron px-1.5 text-center text-xs font-semibold text-ink tabular-nums">{saved.length}</span>
            </button>
            <button
              type="button"
              onClick={() => setLang(lang === 'fr' ? 'en' : 'fr')}
              aria-label={t.langSwitchLabel}
              className="rounded-full px-3 py-1 text-sm text-white/85 ring-1 ring-white/35 hover:bg-white/10 hover:text-white"
            >
              {t.langSwitch}
            </button>
            </div>
          </div>

          <h1 className="mt-10 max-w-[20ch] font-serif text-[2.35rem] leading-[1.08] font-normal tracking-[-0.01em] text-balance sm:mt-14 sm:text-[3.4rem]">
            {t.headline}
          </h1>
          <p className="mt-4 max-w-[48ch] text-[1.05rem] text-white/80">{t.intro}</p>

          <form onSubmit={onSubmit} role="search" className="mt-8">
            <label htmlFor="q" className="sr-only">
              {t.searchLabel}
            </label>
            <div className="flex rounded-xl bg-white p-1.5 shadow-[0_10px_30px_-12px_rgba(18,20,80,0.55)]">
              <input
                id="q"
                type="search"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={t.searchPlaceholder}
                minLength={2}
                maxLength={300}
                autoComplete="off"
                enterKeyHint="search"
                className="min-w-0 flex-1 bg-transparent px-3 py-2.5 text-[1.05rem] text-ink placeholder:text-slate/70 focus:outline-none"
              />
              <button
                type="submit"
                disabled={loading || input.trim().length < 2}
                className="shrink-0 rounded-lg bg-ink px-5 py-2.5 font-semibold text-white hover:bg-majorelle-deep disabled:cursor-not-allowed disabled:opacity-60"
              >
                {t.searchButton}
              </button>
              {loading && <span className="sr-only" role="status">{t.searching}</span>}
            </div>
          </form>

          <p className="mt-4 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-white/75">
            <span>{t.searchedIn}</span>
            {ACTIVE_SOURCES.map((s) => {
              const status = state.kind === 'done' ? state.data.sources_status[s] : undefined
              return (
                <span key={s} className="inline-flex items-center gap-1.5 text-white/90">
                  <span
                    aria-hidden="true"
                    className={`size-2 rounded-full ${status === 'ok' ? 'bg-emerald-300' : status === 'failed' ? 'bg-red-300' : 'bg-white/45'}`}
                  />
                  {sourceName(s)}
                  {status && <span className="sr-only">{status === 'ok' ? t.sourceOk : t.sourceFailed}</span>}
                </span>
              )
            })}
          </p>
        </div>
      </header>

      <main className="mx-auto w-full max-w-3xl flex-1 px-5 pb-16 sm:px-8" aria-live="polite" aria-busy={loading}>
        {view === 'list' && <SavedList lang={lang} onBack={() => setView('search')} />}

        {view === 'search' && state.kind === 'idle' && (
          <section className="pt-10">
            <InstallHint lang={lang} />
            <p className="mt-6 text-slate first:mt-0">{t.tryOne}</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {t.examples.map((ex) => (
                <button
                  key={ex}
                  type="button"
                  onClick={() => submit(ex)}
                  className="rounded-full border border-rule bg-white px-4 py-2 text-[0.95rem] text-ink hover:border-majorelle hover:text-majorelle"
                >
                  {ex}
                </button>
              ))}
            </div>
          </section>
        )}

        {view === 'search' && loading && (
          <ol className="pt-6" aria-hidden="true">
            {[0, 1, 2].map((i) => (
              <li key={i} className="grid grid-cols-[2.25rem_1fr] gap-x-3 border-t border-rule py-6 sm:grid-cols-[3rem_1fr] sm:gap-x-4">
                <span />
                <div className="animate-pulse space-y-3">
                  <div className="h-5 w-4/5 rounded bg-rule" />
                  <div className="h-3.5 w-2/5 rounded bg-rule/80" />
                  <div className="h-3.5 w-full rounded bg-rule/60" />
                  <div className="h-3.5 w-11/12 rounded bg-rule/60" />
                </div>
              </li>
            ))}
          </ol>
        )}

        {view === 'search' && state.kind === 'error' && (
          <div className="mt-10 rounded-lg border border-alert/30 bg-white p-5">
            <p className="text-ink">{state.reason === 'network' ? t.backendDown : t.httpError}</p>
            <button type="button" onClick={() => void run(state.query)} className="mt-3 font-semibold text-majorelle hover:text-majorelle-deep">
              {t.retry}
            </button>
          </div>
        )}

        {view === 'search' && state.kind === 'done' && <Results data={state.data} lang={lang} headingRef={resultsRef} />}
      </main>

      <footer className="border-t border-rule">
        <p className="mx-auto max-w-3xl px-5 pt-6 pb-[max(1.5rem,env(safe-area-inset-bottom))] text-sm text-slate sm:px-8">{t.footer}</p>
      </footer>
    </div>
  )
}

function Results({
  data,
  lang,
  headingRef,
}: {
  data: SearchResponse
  lang: UiLang
  headingRef: RefObject<HTMLHeadingElement | null>
}) {
  const t = strings[lang]
  // Only libraries count here: Unpaywall just adds PDF links and is not a result source.
  const libraries = Object.entries(data.sources_status).filter(([id]) => id !== 'unpaywall')
  const failed = libraries.filter(([, s]) => s === 'failed').map(([id]) => sourceName(id))
  const allFailed = failed.length > 0 && failed.length === libraries.length

  return (
    <section className="pt-8">
      <h2 ref={headingRef} tabIndex={-1} className="font-serif text-2xl text-ink focus:outline-none">
        {t.resultsFor(data.results.length, data.query)}
      </h2>
      {data.cached && <p className="mt-1 text-sm text-slate">{t.fromCache}</p>}

      {allFailed ? (
        <p className="mt-4 rounded-lg border border-alert/30 bg-white p-4 text-ink">{t.allFailed}</p>
      ) : (
        failed.length > 0 && (
          <p className="mt-4 rounded-lg bg-saffron-soft p-4 text-[0.95rem] text-ink">{t.partialFailure(failed.join(', '))}</p>
        )
      )}

      {data.results.length === 0 && !allFailed && <p className="mt-3 text-slate">{t.noResultsHelp}</p>}

      {data.results.length > 0 && (
        <SynthesisPanel key={`${data.query}|${lang}`} papers={data.results} query={data.query} lang={lang} />
      )}

      <ol className="mt-6">
        {data.results.map((p, i) => (
          <ResultItem key={p.id} paper={p} rank={i + 1} lang={lang} />
        ))}
      </ol>
    </section>
  )
}
