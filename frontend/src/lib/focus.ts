/**
 * Focus: work for a while, rest for a little, and again. By voice or by tapping the chip. Ultron says when to change
 * while it is open; on the phone your clock app rings too, because Android stops Ultron's own timers in the background.
 */
import { useEffect, useState } from 'react';

export type Focus = { phase: 'work' | 'rest'; ends: number; work: number; rest: number; round: number; on: string }; // minutes; ends in ms
export type FocusWant = { do: 'start'; work: number; rest: number; on: string } | { do: 'stop' } | { do: 'status' };

const KEY = 'ultron.focus';
const CHANGED = 'ultron-focus';
const LONG = 4; // every fourth rest is a long one

export function readFocus(): Focus | null {
  try {
    const f = JSON.parse(localStorage.getItem(KEY) || 'null');
    return f && Number.isFinite(f.ends) && (f.phase === 'work' || f.phase === 'rest') ? f : null;
  } catch {
    return null;
  }
}
const write = (f: Focus | null) => {
  if (f) localStorage.setItem(KEY, JSON.stringify(f));
  else localStorage.removeItem(KEY);
  window.dispatchEvent(new Event(CHANGED));
};

const NAME = String.raw`(?:focus(?: (?:mode|session|timer|time))?|pomodoro(?: (?:timer|session))?|deep work|फोकस(?: मोड)?|पोमोडोरो)`;
const MIN = String.raw`(\d{1,3})\s*-?\s*(?:minutes?|mins?|मिनट)`;
const START = [
  new RegExp(String.raw`^(?:(?:start|begin|turn on|set|do) )?(?:a |an |my )?(?:${MIN} (?:ka |का )?)?${NAME}(?: (?:for|of) ${MIN})?(?: (?:on|for|to do) (?!mode)(.{2,60}))?(?: (?:start|shuru|on|chalu|lagao|शुरू|चालू)(?: (?:karo|kar do|करो|कर दो))?)?$`, 'iu'),
  new RegExp(String.raw`^(?:help me |let me )?focus (?:for )?${MIN}()(?: (?:on|for) (.{2,60}))?$`, 'iu'),
];
const TIDY = /^[^\p{L}\p{M}\p{N}]*((hey|ok|okay)\s+)?(ultron[\s,.!]+)?((please|can you|could you|zara)\s+)*|([\s,]+(please|ultron|sir))*[^\p{L}\p{M}\p{N}]*$/giu;

/** What *said* asks of the timer, or null. "Focus on the road" is no command: it needs "focus mode", minutes or "start". */
export function focusCommand(said: string): FocusWant | null {
  const t = said.replace(TIDY, '').replace(/[०-९]/g, (d) => String(d.charCodeAt(0) - 0x966)).trim();
  if (new RegExp(String.raw`^(?:stop|end|cancel|exit|quit|turn off) (?:the |my )?${NAME}$|^${NAME} (?:off|stop|over|band (?:karo|kar do)|khatam(?: karo)?|rok(?:o| do)|बंद (?:करो|कर दो))$`, 'iu').test(t)) return { do: 'stop' };
  if (new RegExp(String.raw`^(?:how (?:much time|long) (?:is |do i have )?(?:left|remaining)(?: in (?:my |the )?${NAME})?|${NAME} (?:status|time left|kitna bacha(?: hai)?)|(?:focus )?(?:mein |me )?kitna time bacha(?: hai)?)$`, 'iu').test(t)) return { do: 'status' };
  for (const r of START) {
    const m = t.match(r);
    if (!m) continue;
    const minutes = Number(m[1] ?? m[2] ?? 25);
    if (!/^(?:start|begin|turn on|set|do|help|let)\b|\d|\b(?:mode|session|timer|shuru|chalu|lagao|start|pomodoro)\b|मोड|शुरू|चालू|पोमोडोरो/iu.test(t)) return null;
    if (minutes < 1 || minutes > 180) return null;
    return { do: 'start', work: minutes, rest: Math.max(1, Math.round(minutes / 5)), on: (m[3] ?? '').trim() };
  }
  return null;
}

export function startFocus(w: { work: number; rest: number; on: string }, at = Date.now()): Focus {
  const f: Focus = { phase: 'work', ends: at + w.work * 60_000, work: w.work, rest: w.rest, round: 1, on: w.on };
  write(f);
  return f;
}
export const stopFocus = () => write(null);

/** What comes after this one. When the app was away for long, it doesn't run through the missed rounds: it ends. */
export function nextFocus(f: Focus, at = Date.now()): Focus | null {
  const late = at - f.ends;
  if (late > 10 * 60_000) return null;
  if (f.phase === 'work') return { ...f, phase: 'rest', ends: at + (f.round % LONG === 0 ? f.rest * 3 : f.rest) * 60_000 };
  return { ...f, phase: 'work', round: f.round + 1, ends: at + f.work * 60_000 };
}

export const left = (f: Focus, at = Date.now()): string => {
  const s = Math.max(0, Math.ceil((f.ends - at) / 1000));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
};
export const minutesLeft = (f: Focus, at = Date.now()): number => Math.max(1, Math.round((f.ends - at) / 60_000));

/** The running session and its clock. [turned] hears each change: the new phase, or null when it ended while you were away. */
export function useFocus(turned: (now: Focus | null, before: Focus) => void): { focus: Focus | null; clock: string } {
  const [focus, setFocus] = useState(readFocus);
  const [, tick] = useState(0);
  useEffect(() => {
    const heard = () => setFocus(readFocus());
    window.addEventListener(CHANGED, heard);
    return () => window.removeEventListener(CHANGED, heard);
  }, []);
  useEffect(() => {
    if (!focus) return;
    const id = setInterval(() => {
      if (Date.now() < focus.ends) return tick((n) => n + 1);
      const now = nextFocus(focus);
      write(now);
      turned(now, focus);
    }, 1000);
    return () => clearInterval(id);
  }, [focus, turned]);
  return { focus, clock: focus ? left(focus) : '' };
}
