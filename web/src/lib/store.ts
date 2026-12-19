import { useEffect, useState, useSyncExternalStore } from 'react';

export type Steps = { learn?: boolean; build?: boolean; cert?: boolean };
export type Tracked = { roleId: string; added: string; done: Record<string, Steps> };
export type State = { skills: string[]; found: string[]; source: 'resume' | 'manual' | null; tracked: Tracked[]; city: string; resumeName: string };

const KEY = 'brightpath.v3';
const empty: State = { skills: [], found: [], source: null, tracked: [], city: '', resumeName: '' };
let state: State = (() => { try { return { ...empty, ...JSON.parse(localStorage.getItem(KEY) || '{}') }; } catch { return empty; } })();
const subs = new Set<() => void>();

export function setState(f: (s: State) => State) {
  state = f(state);
  try { localStorage.setItem(KEY, JSON.stringify(state)); } catch { /* private mode */ }
  subs.forEach(x => x());
}
export function useStore(): State {
  return useSyncExternalStore(cb => { subs.add(cb); return () => subs.delete(cb); }, () => state);
}
export const actions = {
  setSkills: (skills: string[], source: State['source'], found?: string[], resumeName?: string) =>
    setState(s => ({ ...s, skills, source, found: found ?? s.found, resumeName: resumeName ?? s.resumeName })),
  toggleSkill: (id: string) => setState(s => ({ ...s, skills: s.skills.includes(id) ? s.skills.filter(x => x !== id) : [...s.skills, id] })),
  track: (roleId: string) => setState(s => s.tracked.some(t => t.roleId === roleId) ? s : ({ ...s, tracked: [...s.tracked, { roleId, added: new Date().toISOString(), done: {} }] })),
  untrack: (roleId: string) => setState(s => ({ ...s, tracked: s.tracked.filter(t => t.roleId !== roleId) })),
  step: (roleId: string, skill: string, k: keyof Steps) => setState(s => ({
    ...s, tracked: s.tracked.map(t => t.roleId !== roleId ? t : ({ ...t, done: { ...t.done, [skill]: { ...t.done[skill], [k]: !t.done[skill]?.[k] } } })),
  })),
  setCity: (city: string) => setState(s => ({ ...s, city })),
  reset: () => setState(() => empty),
};

// ---------- hash router
export function useRoute(): string[] {
  const [h, setH] = useState(location.hash);
  useEffect(() => { const f = () => { setH(location.hash); window.scrollTo(0, 0); }; addEventListener('hashchange', f); return () => removeEventListener('hashchange', f); }, []);
  return h.replace(/^#\/?/, '').split('/').filter(Boolean).map(decodeURIComponent);
}
export const go = (path: string) => { location.hash = '#/' + path; };
