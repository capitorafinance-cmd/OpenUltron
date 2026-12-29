/**
 * Lockdown, the emergency stop. On the phone app it is the phone's own (Lockdown.kt) and is passed on to the linked PC;
 * in a browser it is the PC's (security/lockdown.py). Words, buttons and tiles only switch it on. Releasing it takes a tap:
 * on the phone Android itself asks, on the PC the button in the red bar.
 */
import { invoke } from '@tauri-apps/api/core';
import { useCallback, useEffect, useRef, useState } from 'react';
import { authHeaders } from './api';
import { hub, isSynced, onNativePhone, onWebPhone } from './phone';

const LOCK =
  /^\W*(?:(?:hey |ok(?:ay)? )?ultron[\s,.!]*)?(?:please\s+)?(?:(?:engage|activate|start|go into|enter|initiate)\s+)?(?:the\s+|full\s+)?(?:lock ?down(?:\s+(?:mode|now|on|karo|kar do|protocol))*|emergency (?:stop|lock ?down|halt)|kill ?switch|stop everything|sab ?(?:kuch |kuchh )?(?:band|rok|roko|stop) (?:karo|kar do|do)|sab roko|सब ?(?:कुछ )?(?:बंद|रोक|स्टॉप) ?(?:करो|कर दो|दो)|सब रोको|लॉकडाउन(?: (?:करो|कर दो|ऑन))?)(?:\s+(?:now|abhi|please))*[\s.!।]*$/iu;
const UNLOCK =
  /\b(?:release|lift|end|disable|deactivate|turn off|switch off|exit|hatao|hata do|khatam karo)\b.*\block ?down\b|\block ?down\b.*\b(?:off|hatao|hata do|khatam|over|release)\b|\bunlock (?:yourself|ultron)\b|लॉकडाउन.*(?:हटा|बंद|खत्म)/iu;

export const wantsLock = (said: string): boolean => LOCK.test(said) && !UNLOCK.test(said);
export const wantsUnlock = (said: string): boolean => UNLOCK.test(said);

const CHANGED = 'ultron-lockdown';
let last = false;
const tell = (on: boolean): boolean => {
  last = on;
  window.dispatchEvent(new CustomEvent(CHANGED, { detail: on }));
  return on;
};
/** What was last heard from the phone or the PC, without asking again. */
export const isLocked = (): boolean => last;

const url = () => `${hub()}/v1/ultron/lockdown`;

/** Is it on? Null: nobody could say (an older PC, or no server). */
export async function readLock(): Promise<boolean | null> {
  try {
    if (onNativePhone()) return tell((await invoke<{ locked: boolean }>('plugin:ultronpilot|lockstate')).locked);
    const r = await fetch(url(), { headers: authHeaders(), signal: AbortSignal.timeout(4000) });
    return r.ok ? tell((await r.json()).on === true) : null;
  } catch {
    return null;
  }
}

/** Stops everything, here and on the linked PC. False: it could not be switched on, and the caller must say so. */
export async function lock(): Promise<boolean> {
  const pc = () => fetch(url(), { method: 'POST', headers: authHeaders(), signal: AbortSignal.timeout(5000) }).then((r) => r.ok, () => false);
  if (!onNativePhone()) return (await pc()) && tell(true);
  const mine = await invoke('plugin:ultronpilot|lock').then(() => true, () => false);
  if (mine) tell(true);
  if (isSynced()) void pc();
  return mine;
}

export type Released = 'released' | 'kept' | 'pc'; // pc: only at the PC itself
export async function release(): Promise<Released> {
  if (onNativePhone()) {
    const still = await invoke<{ locked: boolean }>('plugin:ultronpilot|release').then((r) => r.locked, () => true);
    tell(still);
    return still ? 'kept' : 'released';
  }
  if (onWebPhone()) return 'pc';
  const ok = await fetch(url(), { method: 'DELETE', headers: authHeaders() }).then((r) => r.ok, () => false);
  if (ok) tell(false);
  return ok ? 'released' : 'kept';
}

/** Follows it: at once when it changes here, within seconds when it changes elsewhere (the tile, the terminal, the phone). */
export function useLockdown(): { locked: boolean; lock: typeof lock; release: typeof release } {
  const [locked, setLocked] = useState(last);
  useEffect(() => {
    const heard = (e: Event) => setLocked((e as CustomEvent<boolean>).detail);
    const look = () => void (document.hidden || readLock());
    window.addEventListener(CHANGED, heard);
    document.addEventListener('visibilitychange', look);
    look();
    const id = setInterval(look, onNativePhone() ? 2000 : 5000);
    return () => {
      window.removeEventListener(CHANGED, heard);
      document.removeEventListener('visibilitychange', look);
      clearInterval(id);
    };
  }, []);
  return { locked, lock: useCallback(() => lock(), []), release: useCallback(() => release(), []) };
}

const TWICE_MS = 600;
/** Esc twice, on the PC. Counts wherever the first one took you: one Esc also closes panels. */
export function useEscTwice(act: () => void): void {
  // The first Esc may change the page and draw this again: the count has to survive that.
  const run = useRef(act);
  run.current = act;
  useEffect(() => {
    let at = -Infinity;
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== 'Escape' || e.repeat) return;
      const t = performance.now();
      if (t - at < TWICE_MS) run.current();
      at = t;
    };
    window.addEventListener('keydown', onKey, true);
    return () => window.removeEventListener('keydown', onKey, true);
  }, []);
}
