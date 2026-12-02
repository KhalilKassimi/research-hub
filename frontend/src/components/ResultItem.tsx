import { useState } from 'react'
import type { Paper } from '../api'
import { sourceName, strings, type UiLang } from '../i18n'
import { useSavedPapers } from '../lib/saved'
import { PaperSummaryBlock } from './PaperSummaryBlock'

const ABSTRACT_PREVIEW = 320

function formatAuthors(authors: string[], t: (typeof strings)['fr']): string {
  if (authors.length === 0) return t.unknownAuthors
  if (authors.length <= 3) return authors.join(', ')
  return `${authors.slice(0, 3).join(', ')} ${t.andOthers(authors.length - 3)}`
}

export function ResultItem({ paper, rank, lang }: { paper: Paper; rank: number; lang: UiLang }) {
  const t = strings[lang]
  const [expanded, setExpanded] = useState(false)
  const { isSaved, toggle } = useSavedPapers()
  const saved = isSaved(paper.id)
  const abstract = paper.abstract ?? ''
  const isLong = abstract.length > ABSTRACT_PREVIEW
  const shown = expanded || !isLong ? abstract : `${abstract.slice(0, ABSTRACT_PREVIEW).trimEnd()}…`
  const abstractId = `abs-${rank}`

  return (
    <li id={`result-${rank}`} className="grid scroll-mt-4 grid-cols-[2.25rem_1fr] gap-x-3 border-t border-rule py-6 target:bg-majorelle/5 sm:grid-cols-[3rem_1fr] sm:gap-x-4">
      <span aria-hidden="true" className="pt-0.5 text-right font-serif text-2xl leading-none text-majorelle/50 tabular-nums sm:text-3xl">
        {rank}
      </span>
      <article className="min-w-0">
        <h3 className="font-serif text-[1.3rem] leading-snug font-medium text-pretty text-ink sm:text-[1.4rem]">
          {paper.url ? (
            <a href={paper.url} target="_blank" rel="noopener noreferrer" className="decoration-majorelle/40 underline-offset-4 hover:underline">
              {paper.title}
            </a>
          ) : (
            paper.title
          )}
        </h3>

        <p className="mt-1.5 text-[0.95rem] text-slate">
          {formatAuthors(paper.authors, t)}, {paper.year ?? t.unknownYear}
        </p>

        <p className="mt-2 flex flex-wrap items-center gap-1.5 text-sm">
          <span className="rounded-full bg-majorelle/10 px-2.5 py-0.5 font-medium text-majorelle-deep">{sourceName(paper.source)}</span>
          {paper.also_in.map((s) => (
            <span key={s} className="rounded-full border border-rule px-2.5 py-0.5 text-slate" title={`${t.alsoIn} ${sourceName(s)}`}>
              {sourceName(s)}
            </span>
          ))}
        </p>

        {abstract ? (
          <div className="mt-3 max-w-[68ch]">
            <p id={abstractId} className="text-[0.98rem] leading-relaxed text-ink/85">
              {shown}
            </p>
            {isLong && (
              <button
                type="button"
                onClick={() => setExpanded((v) => !v)}
                aria-expanded={expanded}
                aria-controls={abstractId}
                className="mt-1 text-sm font-medium text-majorelle hover:text-majorelle-deep"
              >
                {expanded ? t.readLess : t.readMore}
              </button>
            )}
          </div>
        ) : (
          <p className="mt-3 text-[0.95rem] text-slate italic">{t.noAbstract}</p>
        )}

        <div className="mt-4 flex flex-wrap gap-x-5 gap-y-2 text-sm font-medium">
          {paper.url && (
            <a href={paper.url} target="_blank" rel="noopener noreferrer" className="text-majorelle underline decoration-majorelle/30 underline-offset-4 hover:decoration-majorelle">
              {t.openSource(sourceName(paper.source))}
            </a>
          )}
          {paper.oa_pdf_url && (
            <a href={paper.oa_pdf_url} target="_blank" rel="noopener noreferrer" className="rounded-full bg-saffron-soft px-3 py-0.5 text-[#6b4708] hover:bg-saffron hover:text-ink">
              {t.openPdf}
            </a>
          )}
          {paper.doi && <span className="font-normal text-slate">DOI {paper.doi}</span>}
        </div>

        <PaperSummaryBlock paper={paper} lang={lang}>
          <button
            type="button"
            onClick={() => toggle(paper)}
            aria-pressed={saved}
            className={`rounded-lg px-3.5 py-1.5 text-sm font-semibold ${
              saved ? 'bg-saffron-soft text-[#6b4708] ring-1 ring-saffron hover:bg-saffron/40' : 'text-slate ring-1 ring-rule hover:text-ink hover:ring-slate/50'
            }`}
          >
            {saved ? `✓ ${t.saved}` : t.save}
          </button>
        </PaperSummaryBlock>
      </article>
    </li>
  )
}
