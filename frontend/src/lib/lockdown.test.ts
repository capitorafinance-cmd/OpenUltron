import { beforeEach, expect, it, vi } from 'vitest';

const phone = vi.hoisted(() => ({ native: true, synced: false, fails: false }));
vi.mock('./phone', () => ({ onNativePhone: () => phone.native, onWebPhone: () => false, isSynced: () => phone.synced, hub: () => 'http://pc' }));
vi.mock('./api', () => ({ authHeaders: () => ({}) }));
vi.mock('@tauri-apps/api/core', () => ({
  invoke: async (c: string) => {
    if (phone.fails) throw new Error('gone');
    return { locked: !c.endsWith('release') };
  },
}));
import { isLocked, lock, release, wantsLock, wantsUnlock } from './lockdown';

const asked: string[] = [];
beforeEach(() => {
  Object.assign(phone, { native: true, synced: false, fails: false });
  asked.length = 0;
  vi.stubGlobal('window', new EventTarget());
  vi.stubGlobal('fetch', async (_: string, o: RequestInit) => (asked.push(o.method ?? 'GET'), new Response('{"on":true}')));
});

it.each(['lockdown', 'Ultron, lockdown now', 'emergency stop', 'stop everything', 'sab band karo', 'sab kuch rok do', 'सब बंद करो', 'लॉकडाउन करो', 'lockdown karo'])('locks: %s', (s) => expect([wantsLock(s), wantsUnlock(s)]).toEqual([true, false]));
it.each(['release lockdown', 'lockdown hatao', 'turn off lockdown', 'लॉकडाउन हटाओ'])('never releases by voice: %s', (s) => expect([wantsLock(s), wantsUnlock(s)]).toEqual([false, true]));
it.each(['what was the lockdown in 2020', 'stop', 'light band karo', 'tell me about emergency stops'])('neither: %s', (s) => expect([wantsLock(s), wantsUnlock(s)]).toEqual([false, false]));

it('stops the phone, and the linked PC with it', async () => {
  phone.synced = true;
  expect(await lock()).toBe(true);
  expect(isLocked()).toBe(true);
  expect(asked).toEqual(['POST']);
  expect(await release()).toBe('released');
  expect(isLocked()).toBe(false);
  expect(asked).toEqual(['POST']); // the PC is released at the PC
});
it('says so when it could not be switched on', async () => {
  phone.fails = true;
  expect(await lock()).toBe(false);
});
