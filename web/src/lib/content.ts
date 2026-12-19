import content from '../content/content.json';
import { NOT_GOAL } from '../engine';
(content as any).not_goal?.forEach((x: string) => NOT_GOAL.add(x));
export type Link = { title: string; url: string; kind: string };
const C = content as { docs: Record<string, { title: string; url: string }>; certs: Record<string, { name: string; issuer: string }[]>; projects: Record<string, { title: string; brief: string; skills: string[] }[]> };

export function learnLinks(id: string, name: string): Link[] {
  const q = encodeURIComponent(name);
  const out: Link[] = [];
  if (C.docs[id]) out.push({ ...C.docs[id], kind: 'Official docs' });
  out.push({ title: `${name} beginner course videos`, url: `https://www.youtube.com/results?search_query=${q}+full+course+for+beginners`, kind: 'YouTube' });
  out.push({ title: `${name} on freeCodeCamp`, url: `https://www.freecodecamp.org/news/search/?query=${q}`, kind: 'Free articles' });
  out.push({ title: `${name} courses (audit free)`, url: `https://www.coursera.org/search?query=${q}`, kind: 'Coursera' });
  return out;
}
export const certsFor = (id: string) => C.certs[id] || [];
export function projectsFor(roleId: string, gapIds: string[]) {
  const ps = C.projects[roleId] || [];
  const g = new Set(gapIds);
  return ps.map(p => ({ ...p, hit: p.skills.filter(s => g.has(s)).length })).sort((a, b) => b.hit - a.hit);
}
export function buildBrief(name: string, roleTitle: string) {
  return `Build a small, finished project that uses ${name} the way it is used on the job. Put it on GitHub with a README that says what it does, how to run it, and one thing you learned.`;
}
