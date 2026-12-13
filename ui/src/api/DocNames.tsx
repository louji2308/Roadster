import { createContext, useContext } from 'react';
import type { ReactNode } from 'react';
import { readableText } from './labels';

const NONE: ReadonlyMap<string, string> = new Map();
const DocNamesContext = createContext<ReadonlyMap<string, string>>(NONE);

/** Gives every component below it the run's document id to file name map (empty when the run has none). */
export function DocNamesProvider({ names, children }: { names: ReadonlyMap<string, string>; children: ReactNode }) {
  return <DocNamesContext.Provider value={names}>{children}</DocNamesContext.Provider>;
}

export function useDocNames(): ReadonlyMap<string, string> {
  return useContext(DocNamesContext);
}

/** Server wording with document ids and raw claim keys replaced by readable names. */
export function useReadable(): (text: string) => string {
  const names = useDocNames();
  return (text) => readableText(text, names);
}
