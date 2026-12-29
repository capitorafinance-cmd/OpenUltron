import { beforeEach, expect, it, vi } from 'vitest';

const native = vi.hoisted(() => ({ calls: [] as [string, Record<string, unknown>][], reply: (_c: string): unknown => ({}) }));
vi.mock('@tauri-apps/api/core', () => ({
  Channel: class { onmessage = (_: unknown) => {}; },
  invoke: async (c: string, a: Record<string, unknown>) => (native.calls.push([c, a]), native.reply(c)),
}));
import { creatorCommand, editArgs, editVideo, finishRequest, parseEdit, pickVideo, readDraft, setDraft, shareVideo, studio, type Draft } from './creator';

const VIDEO = { name: 'a.mp4', ms: 60_000, width: 1920, height: 1080, picture: '' };
const DRAFT: Draft = { kind: 'youtube', topic: 'chai', title: 'Chai "ka" secret', hook: 'Suno', text: 'Ek line', tags: '#chai' };
const kept = new Map<string, string>();
beforeEach(() => {
  kept.clear();
  vi.stubGlobal('localStorage', { getItem: (k: string) => kept.get(k) ?? null, setItem: (k: string, v: string) => void kept.set(k, v), removeItem: (k: string) => void kept.delete(k) });
  native.calls.length = 0;
  native.reply = () => ({});
});

it.each([
  ['make it vertical', { shape: 'vertical' }],
  ['ise vertical karo', { shape: 'vertical' }],
  ['crop to 9:16', { shape: 'vertical' }],
  ['fit it in 9:16 with black bars', { shape: 'fit' }],
  ['keep the first 30 seconds', { to: 30 }],
  ['pehle 30 second rakho', { to: 30 }],
  ['remove the first 5 seconds', { from: 5 }],
  ['pehle 5 second hatao', { from: 5 }],
  ['aakhri 10 second kaat do', { drop: 10 }],
  ['keep only the last 15 seconds', { last: 15 }],
  ['trim from 5 to 20 seconds', { from: 5, to: 20 }],
  ['5 se 20 second tak kaato', { from: 5, to: 20 }],
  ['cut from 0:05 to 1:10', { from: 5, to: 70 }],
  ['cut it to 45 seconds', { to: 45 }],
  ['pehle 1 minute rakho aur vertical karo', { to: 60, shape: 'vertical' }],
  ['awaaz hata do', { mute: true }],
  ['put "Nobody tells you this" on the video', { words: 'Nobody tells you this' }],
  ['video par Chai ka raaz likho', { words: 'Chai ka raaz' }],
  ['इसे वर्टिकल करो और पहले ३० सेकंड रखो', { shape: 'vertical', to: 30 }],
])('edit: %s', (said, want) => expect(parseEdit(said)).toEqual(want));
it.each(['cut from 20 to 5 seconds', 'send this to 2 people', 'hello'])('no edit: %s', (said) => expect(parseEdit(said)).toBeNull());

it.each([
  ['pick a video', false, { do: 'pick' }],
  ['video chuno', false, { do: 'pick' }],
  ['वीडियो चुनो', false, { do: 'pick' }],
  ['edit my last video', false, { do: 'latest' }],
  ['Ultron, meri aakhri video ko vertical karo', false, { do: 'latest', edit: { shape: 'vertical' } }],
  ['make my latest video vertical and keep the first 30 seconds', false, { do: 'latest', edit: { shape: 'vertical', to: 30 } }],
  ['make the video vertical', false, { do: 'pick', edit: { shape: 'vertical' } }],
  ['make it vertical', true, { do: 'edit', edit: { shape: 'vertical' } }],
  ['pehle 5 second hatao', true, { do: 'edit', edit: { from: 5 } }],
  ['video edit karo', false, { do: 'pick' }],
  ['write an Instagram caption about street food in Delhi', false, { do: 'draft', kind: 'instagram', topic: 'street food in Delhi' }],
  ['chai banane ke baare me reel ka caption likho', false, { do: 'draft', kind: 'instagram', topic: 'chai banane' }],
  ['write a YouTube title and description about saving money', false, { do: 'draft', kind: 'youtube', topic: 'saving money' }],
  ['hook aur hashtags do', false, { do: 'draft', kind: 'instagram', topic: '' }],
  ['upload this video to YouTube', true, { do: 'share', app: 'YouTube', public: false }],
  ['ise YouTube par upload karo', true, { do: 'share', app: 'YouTube', public: false }],
  ['video instagram pe daal do', true, { do: 'share', app: 'Instagram', public: false }],
  ['upload my video to YouTube publicly', true, { do: 'share', app: 'YouTube', public: true }],
  ['open this video in CapCut', true, null],
  ['share the video with InShot', true, { do: 'share', app: 'InShot', public: false }],
  ['इस वीडियो को यूट्यूब पर अपलोड करो', true, { do: 'share', app: 'YouTube', public: false }],
  ['share this video', true, { do: 'share', app: '', public: false }],
  ['open the studio', false, { do: 'open' }],
])('%s', (said, has, want) => expect(creatorCommand(said, has, false)).toEqual(want));
it('copies only when there is something', () => {
  expect(creatorCommand('caption copy karo', false, true)).toEqual({ do: 'copy' });
  expect(creatorCommand('caption copy karo', false, false)).toBeNull();
});
it.each([
  'send Raj a message on WhatsApp', 'share my location with mom on WhatsApp', 'what is a good caption', 'play the next video', 'open YouTube', 'make me a plan for the day', 'remind me to edit the video at 5 pm', 'cut the cake', 'how do I crop a photo', 'remove the first item from my list', 'volume 40',
])('not for the studio: %s', (said) => expect(creatorCommand(said, false, false)).toBeNull());

it('gives the phone milliseconds inside the video', () => {
  expect(editArgs({ drop: 10 }, 60_000)).toMatchObject({ from: 0, to: 50_000, last: 0 });
  expect(editArgs({ drop: 90 }, 60_000).to).toBe(1); // nothing left: the phone says so
  expect(editArgs({ from: 5, to: 20, shape: 'vertical' }, 60_000)).toEqual({ from: 5000, to: 20000, last: 0, shape: 'vertical', mute: false, words: '' });
});

it('reads the draft of a tidy AI and of a messy one', () => {
  expect(readDraft('youtube', 'chai', 'TITLE: Chai\nHOOK: Suno\nTEXT: line one\nline two\nTAGS: #chai #india')).toEqual({ kind: 'youtube', topic: 'chai', title: 'Chai', hook: 'Suno', text: 'line one\nline two', tags: '#chai #india' });
  expect(readDraft('instagram', 'chai', '**HOOK:** Suno\n**CAPTION:** ek cup\n**HASHTAGS:** chai, desi chai #chai')).toMatchObject({ hook: 'Suno', text: 'ek cup', tags: '#chai #desi' });
  expect(readDraft('youtube', 'chai', 'Just some words')).toMatchObject({ text: 'Just some words', title: '' });
});

it('picks, edits and hands over; the words go to the clipboard', async () => {
  native.reply = (c) => (/pick|edit/.test(c) ? VIDEO : c.endsWith('share') ? { app: 'YouTube' } : {});
  await pickVideo();
  expect(studio().video).toEqual(VIDEO);
  await editVideo({ shape: 'vertical' });
  expect(studio().busy).toBe('');
  setDraft(DRAFT);
  expect(await shareVideo('YouTube')).toBe('YouTube');
  expect(native.calls.map((c) => c[0].split('|')[1])).toEqual(['pick', 'edit', 'copy', 'share']);
  expect(native.calls[2][1].text).toBe('Chai "ka" secret\n\nEk line\n\n#chai');
});

it('Pilot uploads as private unless you said public', () => {
  expect(finishRequest('YouTube', false, DRAFT)).toContain('visibility to Private');
  expect(finishRequest('YouTube', true, DRAFT)).toContain('visibility to Public');
  expect(finishRequest('YouTube', false, DRAFT)).toContain(`Title: "Chai 'ka' secret"`);
  expect(finishRequest('Instagram', false, null)).not.toContain('visibility');
});
