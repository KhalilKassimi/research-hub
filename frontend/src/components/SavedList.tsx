import { useEffect, useRef } from 'react'
import { toBibtex } from '../lib/bibtex'
import { useSavedPapers } from '../lib/saved'
import { sourceName, strings, type UiLang } from '../i18n'

function downloadBib(text: string) {
  const blob = new Blob([text], { type: 'application/x-bibtex;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `research-hub-${new Date().toISOString().slice(0, 10)}.bib`
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}

export function SavedList({ lang, onBack }: { lang: UiLang; onBack: () => void }) {
  const t = strings[lang]
  const { saved, remove } = useSavedPapers()
  const headingRef = useRef<HTMLHeadingElement>(null)

  useEffect(() => headingRef.current?.focus({ preventScroll: true }), [])

  return (
    <section className="pt-8">
      <button type="button" onClick={onBack} className="text-sm font-medium text-majorelle hover:text-majorelle-deep">
        {t.backToSearch}
      </button>
      <h2 ref={headingRef} tabIndex={-1} className="mt-3 font-serif text-3xl text-ink focus:outline-none">
        {t.listTitle}
      </h2>
      <p className="mt-2 max-w-[60ch] text-slate">{t.listIntro}</p>

      {saved.length === 0 ? (
        <p className="mt-8 rounded-lg border border-dashed border-rule bg-white p-5 text-ink">{t.listEmpty}</p>
      ) : (
        <>
          <button
            type="button"
            onClick={() => downloadBib(toBibtex(saved))}
            className="mt-6 rounded-lg bg-majorelle px-4 py-2.5 font-semibold text-white hover:bg-majorelle-deep"
          >
            {t.downloadBib(saved.length)}
          </button>

          <ol className="mt-6">
            {saved.map((p, i) => (
              <li key={p.id} className="grid grid-cols-[2.25rem_1fr_auto] items-start gap-x-3 border-t border-rule py-4 sm:grid-cols-[3rem_1fr_auto] sm:gap-x-4">
                <span aria-hidden="true" className="pt-0.5 text-right font-serif text-xl text-majorelle/50 tabular-nums">
                  {i + 1}
                </span>
                <div className="min-w-0">
                  <p className="font-serif text-[1.15rem] leading-snug text-ink">
                    {p.url ? (
                      <a href={p.url} target="_blank" rel="noopener noreferrer" className="hover:underline decoration-majorelle/40 underline-offset-4">
                        {p.title}
                      </a>
                    ) : (
                      p.title
                    )}
                  </p>
                  <p className="mt-1 text-sm text-slate">
                    {(p.authors.slice(0, 3).join(', ') || t.unknownAuthors) + ', ' + (p.year ?? t.unknownYear)}
                  </p>
                  <p className="mt-0.5 text-sm text-slate">
                    {sourceName(p.source)}
                    {p.doi ? `, DOI ${p.doi}` : ''}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => remove(p.id)}
                  aria-label={t.removeLabel(p.title)}
                  className="rounded-md px-2.5 py-1 text-sm text-slate hover:bg-alert/10 hover:text-alert"
                >
                  {t.remove}
                </button>
              </li>
            ))}
          </ol>
        </>
      )}
    </section>
  )
}
