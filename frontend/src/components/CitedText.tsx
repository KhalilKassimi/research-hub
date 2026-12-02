import { Fragment, type ReactNode } from 'react'
import type { Reference } from '../api'

const MARKER = /\[(\d+(?:\s*,\s*\d+)*)\]/g

/** Renders "claim text [1, 2]" with each number as a link to its source.
 *  `hrefFor` decides where a citation number points (an in-page anchor or the paper URL). */
export function CitedText({
  text,
  refs,
  hrefFor,
  label,
}: {
  text: string
  refs: Reference[]
  hrefFor: (ref: Reference) => string | undefined
  label: (n: string) => string
}) {
  const byN = new Map(refs.map((r) => [r.n, r]))
  const parts: ReactNode[] = []
  let last = 0
  for (const m of text.matchAll(MARKER)) {
    const idx = m.index ?? 0
    parts.push(text.slice(last, idx).trimEnd())
    const nums = m[1].split(',').map((s) => Number(s.trim()))
    parts.push(
      <span key={idx} className="ml-0.5 whitespace-nowrap align-super text-[0.7em] font-semibold">
        [
        {nums.map((n, i) => {
          const ref = byN.get(n)
          const href = ref ? hrefFor(ref) : undefined
          return (
            <Fragment key={n}>
              {i > 0 && ', '}
              {href ? (
                <a
                  href={href}
                  title={ref?.title}
                  aria-label={`${label(String(n))}: ${ref?.title ?? ''}`}
                  className="text-majorelle hover:underline"
                  {...(href.startsWith('#') ? {} : { target: '_blank', rel: 'noopener noreferrer' })}
                >
                  {n}
                </a>
              ) : (
                n
              )}
            </Fragment>
          )
        })}
        ]
      </span>,
    )
    last = idx + m[0].length
  }
  parts.push(text.slice(last))
  return <>{parts}</>
}
