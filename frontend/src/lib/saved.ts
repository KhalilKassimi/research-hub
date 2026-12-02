import { useCallback, useSyncExternalStore } from 'react'
import type { Paper } from '../api'

/** Reading list kept in this browser only (no account in the MVP).
 *  Full paper snapshots are stored so the list and its BibTeX export work offline. */
const KEY = 'rh.saved.v1'
const listeners = new Set<() => void>()
let cache: Paper[] | null = null

function read(): Paper[] {
  if (cache) return cache
  try {
    const raw = JSON.parse(localStorage.getItem(KEY) ?? '[]') as unknown
    cache = Array.isArray(raw) ? (raw.filter((p) => p && typeof p.id === 'string' && typeof p.title === 'string') as Paper[]) : []
  } catch {
    cache = []
  }
  return cache
}

function write(list: Paper[]) {
  cache = list
  try {
    localStorage.setItem(KEY, JSON.stringify(list))
  } catch {
    /* storage full or blocked: keep the in-memory list for this session */
  }
  listeners.forEach((l) => l())
}

function subscribe(listener: () => void) {
  listeners.add(listener)
  // Keep several open tabs in sync.
  const onStorage = (e: StorageEvent) => {
    if (e.key === KEY) {
      cache = null
      listener()
    }
  }
  window.addEventListener('storage', onStorage)
  return () => {
    listeners.delete(listener)
    window.removeEventListener('storage', onStorage)
  }
}

export function useSavedPapers() {
  const saved = useSyncExternalStore(subscribe, read, () => [] as Paper[])
  const isSaved = useCallback((id: string) => saved.some((p) => p.id === id), [saved])
  const toggle = useCallback((paper: Paper) => {
    const list = read()
    write(list.some((p) => p.id === paper.id) ? list.filter((p) => p.id !== paper.id) : [...list, paper])
  }, [])
  const remove = useCallback((id: string) => write(read().filter((p) => p.id !== id)), [])
  return { saved, isSaved, toggle, remove }
}
