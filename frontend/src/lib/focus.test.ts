import { beforeEach, expect, it, vi } from 'vitest';
import { focusCommand, left, nextFocus, readFocus, startFocus, stopFocus } from './focus';

const kept = new Map<string, string>();
beforeEach(() => {
  kept.clear();
  vi.stubGlobal('localStorage', { getItem: (k: string) => kept.get(k) ?? null, setItem: (k: string, v: string) => void kept.set(k, v), removeItem: (k: string) => void kept.delete(k) });
  vi.stubGlobal('window', new EventTarget());
});
it.each([
  ['start focus mode', { do: 'start', work: 25, rest: 5, on: '' }],
  ['focus mode on', { do: 'start', work: 25, rest: 5, on: '' }],
  ['start a pomodoro', { do: 'start', work: 25, rest: 5, on: '' }],
  ['focus for 50 minutes on editing', { do: 'start', work: 50, rest: 10, on: 'editing' }],
  ['start focus for 40 minutes on the script', { do: 'start', work: 40, rest: 8, on: 'the script' }],
  ['focus mode shuru karo', { do: 'start', work: 25, rest: 5, on: '' }],
  ['30 minute ka focus lagao', { do: 'start', work: 30, rest: 6, on: '' }],
  ['पोमोडोरो शुरू करो', { do: 'start', work: 25, rest: 5, on: '' }],
  ['stop focus mode', { do: 'stop' }],
  ['focus band karo', { do: 'stop' }],
  ['how much time is left', { do: 'status' }],
  ['kitna time bacha hai', { do: 'status' }],
])('%s', (said, want) => expect(focusCommand(said)).toEqual(want));
it.each(['focus on the road', 'what is a pomodoro', 'focus', 'set a timer for 10 minutes', 'how do I focus better'])('not: %s', (said) => expect(focusCommand(said)).toBeNull());

it('works, rests, works again, with a long rest after four', () => {
  let f = startFocus({ work: 25, rest: 5, on: '' }, 0);
  expect(readFocus()).toEqual(f);
  expect(left(f, 60_000)).toBe('24:00');
  f = nextFocus(f, f.ends)!;
  expect([f.phase, f.ends]).toEqual(['rest', 30 * 60_000]);
  f = nextFocus(f, f.ends)!;
  expect([f.phase, f.round]).toEqual(['work', 2]);
  const fourth = nextFocus({ ...f, round: 4 }, f.ends)!;
  expect(fourth.ends - f.ends).toBe(15 * 60_000);
  expect(nextFocus(f, f.ends + 11 * 60_000)).toBeNull(); // you were away
  stopFocus();
  expect(readFocus()).toBeNull();
});
