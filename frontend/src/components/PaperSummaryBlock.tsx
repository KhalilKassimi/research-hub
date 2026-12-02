import { useState, type ReactNode } from 'react'
import { aiErrorCode, summarizePaper, type AiErrorCode, type Paper, type PaperSummary } from '../api'
import { strings, type UiLang } from '../i18n'
import { CitedText } from './CitedText'

type State =
  | { kind: 'idle' }
  | { kind: 'loading' }
  | { kind: 'done'; data: PaperSummary; open: boolean }
  | { kind: 'error'; code: AiErrorCode }

export function PaperSummaryBlock({ paper, lang, children }: { paper: Paper; lang: UiLang; children?: ReactNode }) {
  const t = strings[lang]
  const [state, setState] = useState<State>({ kind: 'idle' })
  const panelId = `sum-${paper.id}`

  const load = async () => {
    setState({ kind: 'loading' })
    try {
      const data = await summarizePaper(paper.id, lang)
      if (data.status === 'failed' || data.status === 'not_found' || !data.summary) {
        setState({ kind: 'error', code: (data.error as AiErrorCode | null) ?? 'ai_error' })
      } else {
        setState({ kind: 'done', data, open: true })
      }
    } catch (err) {
      setState({ kind: 'error', code: aiErrorCode(err) })
    }
  }

  const open = state.kind === 'done' && state.open
  const onClick = () => {
    if (state.kind === 'done') setState({ ...state, open: !state.open })
    else void load()
  }

  return (
    <div className="mt-4">
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={onClick}
          disabled={state.kind === 'loading'}
          aria-expanded={state.kind === 'done' ? open : undefined}
          aria-controls={state.kind === 'done' ? panelId : undefined}
          className="rounded-lg border border-majorelle/40 px-3.5 py-1.5 text-sm font-semibold text-majorelle hover:border-majorelle hover:bg-majorelle/5 disabled:cursor-wait disabled:opacity-70"
        >
          {state.kind === 'loading' ? t.summarizing : open ? t.hideSummary : t.summarize}
        </button>
        {children}
      </div>

      {state.kind === 'error' && (
        <p role="alert" className="mt-2 text-sm text-alert">
          {t.aiErrors[state.code]}
        </p>
      )}

      {open && (
        <section id={panelId} aria-label={t.summaryTitle} className="mt-3 max-w-[68ch] border-l-[3px] border-majorelle/70 pl-4">
          <h4 className="text-sm font-semibold text-majorelle-deep">{t.summaryTitle}</h4>
          {state.data.status === 'no_abstract' ? (
            <p className="mt-1.5 text-[0.95rem] text-slate">{state.data.summary}</p>
          ) : (
            <>
              <ul className="mt-1.5 space-y-1.5 text-[0.97rem] leading-relaxed text-ink">
                {state.data.summary!.split('\n').map((line, i) => (
                  <li key={i}>
                    <CitedText
                      text={line}
                      refs={state.data.references}
                      hrefFor={(r) => r.url ?? undefined}
                      label={t.citationLabel}
                    />
                  </li>
                ))}
              </ul>
              {state.data.references.map((r) => (
                <p key={r.n} className="mt-2 text-sm text-slate">
                  [{r.n}]{' '}
                  {r.url ? (
                    <a href={r.url} target="_blank" rel="noopener noreferrer" className="text-majorelle underline decoration-majorelle/30 underline-offset-2">
                      {r.title}
                    </a>
                  ) : (
                    r.title
                  )}
                  {r.year ? `, ${r.year}` : ''}
                </p>
              ))}
              <p className="mt-2 text-xs text-slate">{t.aiNote}</p>
            </>
          )}
        </section>
      )}
    </div>
  )
}
