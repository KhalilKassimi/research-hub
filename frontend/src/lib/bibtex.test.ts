import { describe, expect, it } from 'vitest'
import type { Paper } from '../api'
import { citationKey, escapeBibtex, toBibtex, toBibtexEntry } from './bibtex'

const paper = (over: Partial<Paper> = {}): Paper => ({
  id: 'doi:10.1/x',
  title: 'Gestion de l’eau au Maroc',
  authors: ['Oumayma Nizar', 'Abdessamad Dibi'],
  year: 2026,
  source: 'openalex',
  abstract: null,
  doi: '10.1/x',
  url: 'https://example.org/x',
  oa_pdf_url: null,
  language: 'fr',
  also_in: [],
  ...over,
})

describe('citationKey', () => {
  it('uses first author last name, year and first meaningful title word', () => {
    expect(citationKey(paper())).toBe('nizar2026gestion')
  })
  it('handles "Last, First", accents and missing data', () => {
    expect(citationKey(paper({ authors: ['Élbaz, Karim'], title: 'L’énergie solaire' }))).toBe('elbaz2026energie')
    expect(citationKey(paper({ authors: [], year: null, title: 'Le' }))).toBe('anonnd')
  })
})

describe('escapeBibtex', () => {
  it('escapes LaTeX specials and removes braces', () => {
    expect(escapeBibtex('R&D: 50% of $x_1 #1 {bad}')).toBe('R\\&D: 50\\% of \\$x\\_1 \\#1 bad')
    expect(escapeBibtex('a\\b ~ c^d')).toBe('a b \\textasciitilde{} c\\textasciicircum{}d')
  })
})

describe('toBibtex', () => {
  it('writes a @misc entry with only real fields', () => {
    const entry = toBibtexEntry(paper({ doi: null, url: null, language: null }), 'k')
    expect(entry).toBe(
      '@misc{k,\n  title = {{Gestion de l’eau au Maroc}},\n  author = {Oumayma Nizar and Abdessamad Dibi},\n  year = {2026},\n  note = {Source: OpenAlex}\n}',
    )
    expect(entry).not.toContain('doi')
  })

  it('falls back to the DOI link when there is no landing page', () => {
    expect(toBibtexEntry(paper({ url: null }), 'k')).toContain('url = {https://doi.org/10.1/x}')
  })

  it('names the Toubkal catalogue as the source', () => {
    expect(toBibtexEntry(paper({ source: 'toubkal' }), 'k')).toContain('note = {Source: Toubkal, catalogue national des thèses (IMIST, Maroc)}')
  })

  it('makes duplicate keys unique', () => {
    const bib = toBibtex([paper({ id: 'a' }), paper({ id: 'b' }), paper({ id: 'c' })])
    expect(bib.match(/@misc\{[^,]+/g)).toEqual(['@misc{nizar2026gestion', '@misc{nizar2026gestiona', '@misc{nizar2026gestionb'])
  })

  it('keeps every entry brace-balanced', () => {
    const bib = toBibtex([paper({ title: 'Weird {title} with } braces {' }), paper({ authors: ['A {B}'] })])
    let depth = 0
    for (const ch of bib.replace(/\\[{}]/g, '')) {
      if (ch === '{') depth++
      if (ch === '}') depth--
      expect(depth).toBeGreaterThanOrEqual(0)
    }
    expect(depth).toBe(0)
  })
})
