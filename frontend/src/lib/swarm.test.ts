import { expect, it, vi } from 'vitest';

const ai = vi.hoisted(() => ({ asked: [] as [string, string][] }));
vi.mock('./ask', () => ({ askAi: async (system: string, user: string) => (ai.asked.push([system, user]), ['found it', 'do it', 'SAY: Start today.\nPLAN: 1. Begin.'][ai.asked.length - 1]) }));
vi.mock('./skills', () => ({ lookup: async (k: string) => k, readResults: () => ['A (a.com): x'], readNews: () => { throw new Error('away'); } }));
import { readFinal, runTeam, teamTask } from './swarm';

it.each([
  ['ask the team to plan my YouTube channel', 'plan my YouTube channel'],
  ['Ultron, team: which mic is best under 2000', 'which mic is best under 2000'],
  ['team se pucho channel kaise badhaye', 'channel kaise badhaye'],
])('%s', (said, want) => expect(teamTask(said)).toBe(want));
it.each(['which team won yesterday', 'the team is good', 'India ki team ka score'])('not: %s', (said) => expect(teamTask(said)).toBeNull());

it('each reads the one before, and the look-up is real', async () => {
  const steps: string[] = [];
  const out = await runTeam('grow a channel', '', new AbortController().signal, (s) => steps.push(s));
  expect(steps).toEqual(['Researcher', 'Architect', 'Reviewer']);
  expect(ai.asked[0][1]).toContain('A (a.com): x');
  expect(ai.asked[1][1]).toContain('found it');
  expect(ai.asked[2][1]).toContain('do it');
  expect(out).toMatchObject({ say: 'Start today.', final: '1. Begin.', sources: 1 });
});
it('forgives a Reviewer without labels', () => expect(readFinal('Fine. Start now. Then more.')).toEqual({ say: 'Fine. Start now.', final: 'Fine. Start now. Then more.' }));
