import { describe, expect, it } from 'vitest';
import { readFileSync, existsSync } from 'node:fs';
import { buildModel, extractSkills, gaps, rank } from './engine';

const dir = new URL('../public/model/', import.meta.url).pathname;
const has = existsSync(dir + 'classifier.json');
const load = (f: string) => JSON.parse(readFileSync(dir + f, 'utf8'));

describe.skipIf(!has)('engine on the built model', () => {
  const model = has ? buildModel({ skills: load('skills.json'), roles: load('roles.json'), clf: load('classifier.json'), prereqs: load('prereqs.json'), bench: load('benchmarks.json'), metrics: load('metrics.json'), meta: load('meta.json') }) : (null as any);
  it('finds skills in resume text, including tricky names', () => {
    const ids = extractSkills(model, 'Skills: Python, SQL, C++, Node.js, React and Docker. Wrote services in Go.').map(f => f.id);
    for (const id of ['python', 'sql', 'cpp', 'node-js', 'react', 'docker']) if (model.byId[id]) expect(ids).toContain(id);
  });
  it('does not read the word "go" or a lone "C" in prose as a skill', () => {
    const ids = extractSkills(model, 'I want to go further. Grade C in chemistry.').map(f => f.id);
    expect(ids).not.toContain('go-lang'); expect(ids).not.toContain('c-lang');
  });
  it('ranks every role and keeps scores sane', () => {
    const ms = rank(model, new Set(['python', 'sql']));
    expect(ms.length).toBe(model.clf.roles.length);
    ms.forEach(m => { expect(m.cov).toBeGreaterThanOrEqual(0); expect(m.cov).toBeLessThanOrEqual(1); });
  });
  it('gap plan never suggests a skill you have', () => {
    const have = new Set(['python']);
    for (const r of model.roles) gaps(model, r.id, have).forEach(g => expect(have.has(g.id)).toBe(false));
  });
});
