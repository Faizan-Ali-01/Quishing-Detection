import { httpAnalyzer } from './client'
import { mockAnalyzer } from './mock'

export const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true'

/** The one object the UI talks to. Switch with `npm run dev:mock` / VITE_USE_MOCK. */
export const analyzer = USE_MOCK ? mockAnalyzer : httpAnalyzer

export * from './types'
