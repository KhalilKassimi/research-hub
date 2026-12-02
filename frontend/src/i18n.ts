export type UiLang = 'fr' | 'en'

const fr = {
  brand: 'Research Hub',
  headline: 'Trouvez les thèses et articles qui parlent de votre sujet.',
  intro: 'Une seule recherche, dans plusieurs bibliothèques scientifiques à la fois.',
  searchLabel: 'Sujet de recherche',
  searchPlaceholder: 'Ex. : gestion de l’eau au Maroc',
  searchButton: 'Chercher',
  searching: 'Recherche en cours…',
  searchedIn: 'Bibliothèques interrogées :',
  tryOne: 'Essayez un sujet :',
  examples: ['Gestion de l’eau au Maroc', 'Énergie solaire', 'Intelligence artificielle et éducation'],
  resultsFor: (n: number, q: string) =>
    n === 0 ? `Aucun résultat pour « ${q} »` : `${n} résultat${n > 1 ? 's' : ''} pour « ${q} »`,
  noResultsHelp: 'Essayez des mots plus généraux, ou le même sujet en anglais.',
  fromCache: 'résultats enregistrés il y a moins de 24 h',
  sourceOk: 'a répondu',
  sourceFailed: 'n’a pas répondu',
  partialFailure: (names: string) =>
    `${names} n’a pas répondu à temps. Les résultats ci-dessous viennent des autres bibliothèques.`,
  allFailed: 'Aucune bibliothèque n’a répondu. Réessayez dans un instant.',
  backendDown: 'Le serveur de recherche est injoignable. Vérifiez qu’il tourne sur le port 8000, puis réessayez.',
  httpError: 'La recherche a échoué côté serveur. Réessayez dans un instant.',
  retry: 'Réessayer',
  noAbstract: 'Pas de résumé disponible pour ce document.',
  readMore: 'Lire la suite',
  readLess: 'Réduire',
  openSource: (s: string) => `Voir sur ${s}`,
  openPdf: 'PDF en libre accès',
  alsoIn: 'aussi dans',
  unknownYear: 'année inconnue',
  unknownAuthors: 'auteur inconnu',
  andOthers: (n: number) => `et ${n} autre${n > 1 ? 's' : ''}`,
  footer: 'Chaque résultat vient directement d’une bibliothèque publique, avec son lien d’origine.',
  langSwitch: 'English',
  langSwitchLabel: 'Switch to English',
}

const en: typeof fr = {
  brand: 'Research Hub',
  headline: 'Find the theses and papers written on your topic.',
  intro: 'One search, across several research libraries at once.',
  searchLabel: 'Research topic',
  searchPlaceholder: 'e.g. water management in Morocco',
  searchButton: 'Search',
  searching: 'Searching…',
  searchedIn: 'Libraries searched:',
  tryOne: 'Try a topic:',
  examples: ['Water management in Morocco', 'Solar energy', 'Artificial intelligence in education'],
  resultsFor: (n: number, q: string) =>
    n === 0 ? `No results for “${q}”` : `${n} result${n > 1 ? 's' : ''} for “${q}”`,
  noResultsHelp: 'Try broader words, or the same topic in French.',
  fromCache: 'results saved less than 24 h ago',
  sourceOk: 'responded',
  sourceFailed: 'did not respond',
  partialFailure: (names: string) =>
    `${names} did not respond in time. The results below come from the other libraries.`,
  allFailed: 'No library responded. Try again in a moment.',
  backendDown: 'The search server can’t be reached. Check that it is running on port 8000, then try again.',
  httpError: 'The search failed on the server. Try again in a moment.',
  retry: 'Try again',
  noAbstract: 'No abstract available for this document.',
  readMore: 'Read more',
  readLess: 'Show less',
  openSource: (s: string) => `View on ${s}`,
  openPdf: 'Open-access PDF',
  alsoIn: 'also in',
  unknownYear: 'year unknown',
  unknownAuthors: 'unknown author',
  andOthers: (n: number) => `and ${n} other${n > 1 ? 's' : ''}`,
  footer: 'Every result comes straight from a public library, with its original link.',
  langSwitch: 'Français',
  langSwitchLabel: 'Passer en français',
}

export const strings: Record<UiLang, typeof fr> = { fr, en }

// Display names for backend source ids.
export const SOURCE_NAMES: Record<string, string> = {
  openalex: 'OpenAlex',
  toubkal: 'Toubkal',
  semantic_scholar: 'Semantic Scholar',
  hal: 'HAL',
  thesesfr: 'theses.fr',
  crossref: 'Crossref',
  core: 'CORE',
}

// Sources the backend queries today; shown before the first search.
export const ACTIVE_SOURCES = ['openalex', 'toubkal']

export const sourceName = (id: string) => SOURCE_NAMES[id] ?? id
