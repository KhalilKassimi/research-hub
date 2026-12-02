import type { Paper } from '../api'

/** Where each source's records come from, written into the BibTeX `note` field.
 *  We don't know a work's type (article, thesis, book…), so entries are @misc
 *  rather than a guessed @article or @phdthesis. */
const SOURCE_NOTES: Record<string, string> = {
  openalex: 'OpenAlex',
  toubkal: 'Toubkal, catalogue national des thèses (IMIST, Maroc)',
  semantic_scholar: 'Semantic Scholar',
  hal: 'HAL',
  thesesfr: 'theses.fr',
  crossref: 'Crossref',
  core: 'CORE',
}

const STOP = new Set(['the', 'a', 'an', 'of', 'on', 'in', 'for', 'le', 'la', 'les', 'de', 'des', 'du', 'l', 'd', 'un', 'une', 'et', 'and'])

function ascii(s: string): string {
  return s.normalize('NFKD').replace(/[̀-ͯ]/g, '').replace(/[^A-Za-z0-9]/g, '')
}

/** Escape LaTeX special characters and drop braces so every field stays balanced. */
export function escapeBibtex(value: string): string {
  return value
    .replace(/\s+/g, ' ')
    .trim()
    .replace(/\\/g, ' ')
    .replace(/[{}]/g, '')
    .replace(/([&%$#_])/g, '\\$1')
    .replace(/~/g, '\\textasciitilde{}')
    .replace(/\^/g, '\\textasciicircum{}')
}

/** Last name of an author written either "First Last" or "Last, First". */
function lastName(author: string): string {
  const a = author.trim()
  if (a.includes(',')) return a.split(',')[0]
  const parts = a.split(/\s+/)
  return parts[parts.length - 1] ?? a
}

export function citationKey(p: Paper): string {
  const author = p.authors[0] ? ascii(lastName(p.authors[0])).toLowerCase() : 'anon'
  const word = p.title
    .split(/[\s'’:,.;!?()-]+/)
    .map((w) => ascii(w).toLowerCase())
    .find((w) => w.length > 2 && !STOP.has(w))
  return `${author || 'anon'}${p.year ?? 'nd'}${word ?? ''}`
}

function field(name: string, value: string | number | null | undefined): string | null {
  if (value === null || value === undefined || value === '') return null
  return `  ${name} = {${typeof value === 'number' ? value : escapeBibtex(value)}}`
}

export function toBibtexEntry(p: Paper, key: string): string {
  const fields = [
    // Double braces keep the title's capitalization as published.
    p.title ? `  title = {{${escapeBibtex(p.title)}}}` : null,
    field('author', p.authors.map((a) => a.trim()).filter(Boolean).join(' and ')),
    field('year', p.year),
    field('doi', p.doi),
    field('url', p.url ?? (p.doi ? `https://doi.org/${p.doi}` : null)),
    field('language', p.language),
    field('note', `Source: ${SOURCE_NOTES[p.source] ?? p.source}`),
  ].filter((f): f is string => f !== null)
  return `@misc{${key},\n${fields.join(',\n')}\n}`
}

/** One .bib file for the whole list, with unique citation keys (smith2020water, smith2020watera, …). */
export function toBibtex(papers: Paper[]): string {
  const used = new Map<string, number>()
  const entries = papers.map((p) => {
    const base = citationKey(p)
    const n = used.get(base) ?? 0
    used.set(base, n + 1)
    const key = n === 0 ? base : `${base}${String.fromCharCode(96 + n)}`
    return toBibtexEntry(p, key)
  })
  return entries.join('\n\n') + '\n'
}
