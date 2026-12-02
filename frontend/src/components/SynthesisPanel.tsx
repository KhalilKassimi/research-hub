import { useState } from 'react'
import { aiErrorCode, synthesize, type AiErrorCode, type Paper, type SynthesizeResponse } from '../api'
import { strings, type UiLang } from '../i18n'
import { CitedText } from './CitedText'

const MAX_PAPERS = 10

type State =
  | { kind: 'idle' }
  | { kind: 'loading' }
  | { kind: 'done'; data: SynthesizeResponse }
  | { kind: 'error'; code: AiErrorCode }

/** One synthesis paragraph across the top results that have an abstract. */
export function SynthesisPanel({ papers, query, lang }: { papers: Paper[]; query: string; lang: UiLang }) {
  const t = strings[lang]
  const [state, setState] = useState<State>({ kind: 'idle' })
  const candidates = papers.filter((p) => p.abstract).slice(0, MAX_PAPERS)
  // Rank of each paper in the result list, so citations can jump to it.
  const rankOf = new Map(papers.map((p, i) => [p.id, i + 1]))

  if (candidates.length < 2) {
    return <p className="mt-4 text-sm text-slate">{t.synthesisUnavailable}</p>
  }

  const run = async () => {
    setState({ kind: 'loading' })
    try {
      setState({ kind: 'done', data: await synthesize(candidates.map((p) => p.id), lang, query) })
    } catch (err) {
      setState({ kind: 'error', code: aiErrorCode(err) })
    }
  }

  return (
    <div className="mt-5">
      {state.kind !== 'done' && (
        <button
          type="button"
          onClick={() => void run()}
          disabled={state.kind === 'loading'}
          className="rounded-lg bg-majorelle px-4 py-2.5 font-semibold text-white hover:bg-majorelle-deep disabled:cursor-wait disabled:opacity-70"
        >
          {state.kind === 'loading' ? t.synthesizing : t.synthesize(candidates.length)}
        </button>
      )}

      {state.kind === 'error' && (
        <p role="alert" className="mt-2 text-sm text-alert">
          {t.aiErrors[state.code]}
        </p>
      )}

      {state.kind === 'done' && (
        <section aria-label={t.synthesisTitle} className="rounded-xl bg-white p-5 ring-1 ring-rule sm:p-6">
          <h3 className="font-serif text-xl text-ink">{t.synthesisTitle}</h3>
          <p className="mt-3 max-w-[68ch] font-serif text-[1.12rem] leading-[1.7] text-ink">
            <CitedText
              text={state.data.synthesis}
              refs={state.data.citations}
              hrefFor={(r) => (rankOf.has(r.paper_id) ? `#result-${rankOf.get(r.paper_id)}` : (r.url ?? undefined))}
              label={t.citationLabel}
            />
          </p>

          <h4 className="mt-5 text-sm font-semibold text-slate">{t.synthesisSources}</h4>
          <ol className="mt-2 space-y-1.5 text-sm">
            {state.data.citations.map((r) => (
              <li key={r.n} className="grid grid-cols-[2rem_1fr] text-slate">
                <span>[{r.n}]</span>
                <span>
                  {r.url ? (
                    <a href={r.url} target="_blank" rel="noopener noreferrer" className="text-majorelle underline decoration-majorelle/30 underline-offset-2">
                      {r.title}
                    </a>
                  ) : (
                    <span className="text-ink">{r.title}</span>
                  )}
                  {r.year ? `, ${r.year}` : ''}
                </span>
              </li>
            ))}
          </ol>
          {state.data.excluded.length > 0 && <p className="mt-3 text-xs text-slate">{t.synthesisExcluded(state.data.excluded.length)}</p>}
          <p className="mt-1 text-xs text-slate">{t.aiNote}</p>
        </section>
      )}
    </div>
  )
}
