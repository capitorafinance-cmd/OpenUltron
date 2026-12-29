/**
 * Instant phone commands, understood here without an AI: they work at once, offline and with no key.
 * Each pattern must cover the whole sentence; anything longer goes to the AI or to Pilot.
 * Adapted from Vikas Kashyap's Ultron phone app (mobile/src/phone/commands.ts). CommandPlugin.kt does them.
 */
import { invoke } from '@tauri-apps/api/core';
import { brief } from './brief';

export type Command = { action: string; text?: string; number?: number; hour?: number; minute?: number };

/** "7", "7:30 am", "19:05", "noon": the next time the clock shows that. */
export function nextClock(text: string, now: Date, morning = false): Date | null {
  const t = text.trim().toLowerCase().replace(/\./g, '').replace(/\s*o'?clock/, '');
  let h: number, mi = 0, half = '';
  if (t === 'noon' || t === 'midnight') h = t === 'noon' ? 12 : 0;
  else {
    const m = t.match(/^(\d{1,2})(?:[: ](\d{2}))?\s*(am|pm)?$/);
    if (!m) return null;
    h = Number(m[1]);
    mi = Number(m[2] ?? 0);
    half = m[3] ?? '';
    if (h > 23 || mi > 59 || (half && (h < 1 || h > 12))) return null;
    if (half) h = (h % 12) + (half === 'pm' ? 12 : 0);
  }
  const at = new Date(now);
  at.setHours(h, mi, 0, 0);
  // A bare "7" may mean the evening, whichever comes first; "wake me at 7" never does.
  const vague = !half && h >= 1 && h <= 12 && t !== 'noon' && !morning;
  while (at <= now) at.setTime(at.getTime() + (vague ? 12 : 24) * 3600_000);
  return at;
}

const UNIT: Record<string, number> = { s: 1, m: 60, h: 3600 };
const WORDS: Record<string, number> = { a: 1, an: 1, one: 1, two: 2, three: 3, five: 5, ten: 10, fifteen: 15, twenty: 20, thirty: 30 };
const SPAN = String.raw`(\d{1,4}|an?|one|two|three|five|ten|fifteen|twenty|thirty)\s*-?\s*(seconds?|secs?|minutes?|mins?|hours?|hrs?)`;
const seconds = (n: string, unit: string) => (WORDS[n.toLowerCase()] ?? Number(n)) * UNIT[unit[0].toLowerCase()];
const CLOCK = String.raw`([\d:. ]+(?:[ap]\.?m\.?)?|noon|midnight)`;
const NAME = String.raw`([\p{L}\p{M}\p{N} .'&+-]{1,40}?)(?: app)?`;
const PIECE = String.raw`(?:(?:the|this|my) )?(?:song|track|music|video|playback|audio)`;

const alarm = (at: Date | null, text = ''): Command | null =>
  at && { action: 'alarm', hour: at.getHours(), minute: at.getMinutes(), text: text.trim() };
// A reminder is an alarm or timer with your words on it: the clock app rings on time, also after a restart.
// ponytail: so it reaches 24 hours ahead; later days need the calendar.
const DAY = 24 * 3600_000;
const remindIn = (what: string, s: number): Command => (s >= 1 && s * 1000 <= DAY ? { action: 'remindin', number: s, text: what.trim() } : { action: 'toofar' });
function remindAt(what: string, clock: string, tomorrow: boolean, now: Date): Command | null {
  // "tomorrow at 9" is its morning; read it from midnight.
  const from = tomorrow ? new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1, 0, 0, -1) : now;
  const at = nextClock(clock, from, tomorrow);
  if (!at) return null;
  return at.getTime() - now.getTime() > DAY ? { action: 'toofar' } : { action: 'remindat', hour: at.getHours(), minute: at.getMinutes(), text: what.trim() };
}
const torch = (how: string): Command => ({ action: 'torch', number: /on|enable/i.test(how) ? 1 : 0 });
const LIGHT = String.raw`(?:the |my )?(?:flash ?light|torch(?: ?light)?)`;

const DOIT = String.raw`(?: (?:karo|kar do|kardo|kar|do|de|dijiye|dena|hai|na|करो|कर दो|दो|दीजिए))*`;
const LIGHT_HI = String.raw`(?:(?:phone (?:ki|ka) )?(?:flash ?light|torch(?: ?light)?|टॉर्च|फ्लैशलाइट))`;
const SONG_HI = String.raw`(?:gaa?n[ae]|music|song|गान[ाे]|म्यूजिक|म्यूज़िक)`;
const HI_NUMBERS: Record<string, number> = { ek: 1, do: 2, teen: 3, paanch: 5, das: 10, pandrah: 15, bees: 20, tees: 30, एक: 1, दो: 2, तीन: 3, पांच: 5, पाँच: 5, दस: 10, पंद्रह: 15, बीस: 20, तीस: 30 };

/** Android settings pages, by what people call them. CommandPlugin.kt has the same names. */
const PAGES: Record<string, string> = {
  '': 'main', phone: 'main', wifi: 'wifi', 'wi-fi': 'wifi', bluetooth: 'bluetooth', display: 'display', screen: 'display', sound: 'sound',
  volume: 'sound', battery: 'battery', storage: 'storage', apps: 'apps', app: 'apps', location: 'location', notification: 'notifications', notifications: 'notifications',
};

type Rule = [string, (m: RegExpMatchArray, now: Date) => Command | null];
const RULES: Rule[] = [
  [`(?:pause|stop|halt)(?: playing)? ${PIECE}|pause|stop playing`, () => ({ action: 'pause' })],
  [`(?:resume|continue|unpause)(?: playing)? ${PIECE}|play (?:some |the |my )?music`, () => ({ action: 'play' })],
  ['(?:(?:play|skip to|go to) )?(?:the )?next (?:song|track|video)|skip (?:this |the )?(?:song|track|video)', () => ({ action: 'next' })],
  ['(?:(?:play|go (?:back )?to) )?(?:the )?(?:previous|last) (?:song|track|video)', () => ({ action: 'previous' })],
  ['(?:turn )?(?:the )?volume (up|down)|turn (up|down) (?:the )?volume|(?:make it |play it )?(louder|quieter)', (m) => ({ action: /up|louder/i.test(m[1] ?? m[2] ?? m[3]) ? 'louder' : 'quieter' })],
  ['(?:set (?:the |my )?|turn (?:the |my )?)?volume (?:to |at )?(\\d{1,3})\\s*(?:%|percent)?', (m) => (Number(m[1]) <= 100 ? { action: 'volume', number: Number(m[1]) } : null)],
  ['mute(?: (?:the )?(?:sound|volume|music|phone))?', () => ({ action: 'volume', number: 0 })],
  [`(?:turn|switch) (on|off) ${LIGHT}|(enable|disable) ${LIGHT}|(?:turn |switch )?${LIGHT} (on|off)`, (m) => torch(m[1] ?? m[2] ?? m[3])],
  [`(?:set|create|make) (?:an |my )?alarm (?:for |at )?${CLOCK}(?: (?:called|named|for|to) (.{1,60}))?`, (m, now) => alarm(nextClock(m[1], now), m[2])],
  [`wake me(?: up)? at ${CLOCK}`, (m, now) => alarm(nextClock(m[1], now, true), 'Wake up')],
  [
    `(?:(?:set|start) (?:a |an )?)?(?:timer (?:for |of )?${SPAN}|${SPAN} timer)`,
    (m) => {
      const s = seconds(m[1] ?? m[3], m[2] ?? m[4]);
      return s >= 1 && s <= 86400 ? { action: 'timer', number: s } : null;
    },
  ],
  [`remind me (?:in|after) ${SPAN} (?:to|about|that) (.{2,100})`, (m) => remindIn(m[3], seconds(m[1], m[2]))],
  [`remind me (?:to|about|that) (.{2,100}?) (?:in|after) ${SPAN}`, (m) => remindIn(m[1], seconds(m[2], m[3]))],
  [`remind me (tomorrow )?at ${CLOCK}( tomorrow)? (?:to|about|that) (.{2,100})`, (m, now) => remindAt(m[4], m[2], !!(m[1] || m[3]), now)],
  [`remind me (tomorrow )?(?:to|about|that) (.{2,100}?)( tomorrow)? at ${CLOCK}( tomorrow)?`, (m, now) => remindAt(m[2], m[4], !!(m[1] || m[3] || m[5]), now)],
  ["what(?:'?s| is) (?:my |the )?battery(?: level| status| percentage)?|how much battery (?:do i have|is left)(?: left)?|(?:my )?battery (?:level|status|percentage)", () => ({ action: 'battery' })],
  ['(?:open|show|go to) (?:the |my )?(?:([\\p{L}-]+) )?settings', (m) => {
    const page = PAGES[(m[1] ?? '').toLowerCase()];
    return page ? { action: 'settings', text: page } : null;
  }],
  // "for Pune" is a city; "in Hindi" and "in two sentences" say how, and that is for the AI.
  [`(?:(?:give|read|tell) me |what(?:'?s| is) |start |read )?(?:(?:my|the|a|today'?s) )?(?:morning|daily) brief(?:ing)?(?: (?:for|in) (?!(?:english|hindi|hinglish|spanish|portuguese|german|french|russian|korean|chinese)$)(?!.*\\b(?:sentences?|words?|minutes?|seconds?|short|detail|my|me|the|today|tomorrow)\\b)([\\p{L}\\p{M} .'-]{2,50}))?|brief me`, (m) => ({ action: 'brief', text: (m[1] ?? '').trim() })],
  // A number only: names need the contacts permission, which comes later.
  ['(?:call|dial|phone) (\\+?[\\d ()-]{3,20})', (m) => ({ action: 'call', text: m[1].replace(/[^\d+]/g, '') })],
  ['play (?!(?:me |a |an |the |some |any |my )*(?:games?|quiz|chess|cards|trivia|music|songs?|videos?|something|anything|along|with|it|that|this|them|one|store)$)(?!.*\\b(?:game|quiz|chess|with me|and then)\\b)(.{2,80})', (m) => {
    const what = m[1].replace(/^(?:me )?(?:(?:a|the|this|some) )?(?:(?:song|track|video)s? (?:called|named|of|by) )?/i, '').trim();
    const on = what.match(/^(.{2,}) (?:on|in|with) (youtube|spotify)$/i);
    return what.split(/\s+/).length > 10 ? null : { action: 'playthis', text: on ? on[1] : what };
  }],
  // The same in Hinglish and Hindi, as people say it.
  [`${LIGHT_HI} (?:ko )?(jala\\w*|on|chalu|chaalu|jla\\w*|band|bujha\\w*|off|जला\\S*|चालू|ऑन|बंद|बुझा\\S*|ऑफ)${DOIT}`, (m) => ({ action: 'torch', number: /band|bujha|off|बंद|बुझा|ऑफ/iu.test(m[1]) ? 0 : 1 })],
  [`(?:volume|awaa?z|sound|वॉल्यूम|आवाज़?) (?:ko )?(?:thod[ai] |थोड़[ाी] )?(badha\\w*|tez|zyada|up|kam|dheem[ai]|down|बढ़ा\\S*|तेज़?|ज़्यादा|कम|धीमी?)${DOIT}`, (m) => ({ action: /kam|dheem|down|कम|धीम/iu.test(m[1]) ? 'quieter' : 'louder' })],
  [`(?:volume|awaa?z|वॉल्यूम|आवाज़?) (\\d{1,3})\\s*(?:%|percent|प्रतिशत)?${DOIT}`, (m) => (Number(m[1]) <= 100 ? { action: 'volume', number: Number(m[1]) } : null)],
  [`(?:phone |mobile )?(?:mute|silent|म्यूट|साइलेंट)${DOIT}|(?:awaa?z|आवाज़?) (?:band|बंद)${DOIT}`, () => ({ action: 'volume', number: 0 })],
  [`${SONG_HI} (?:ko )?(?:rok\\w*|band|pause|stop|रोक\\S*|बंद)${DOIT}`, () => ({ action: 'pause' })],
  [`${SONG_HI} (?:chala\\w*|chalu|baja\\w*|play|shuru|चला\\S*|चालू|बजा\\S*|शुरू)${DOIT}`, () => ({ action: 'play' })],
  [`(?:agla|next|अगला) ${SONG_HI}(?: (?:chala\\w*|baja\\w*|lagao|laga|play|चला\\S*|बजा\\S*|लगाओ))?${DOIT}`, () => ({ action: 'next' })],
  [`(?:pichh?la|previous|पिछला) ${SONG_HI}(?: (?:chala\\w*|baja\\w*|lagao|laga|play|चला\\S*|बजा\\S*|लगाओ))?${DOIT}`, () => ({ action: 'previous' })],
  ['(?:phone (?:ki|me|mein) |meri )?battery (?:kitni|kitna)(?: (?:hai|bachi|bacha)){0,2}|(?:फोन की )?बैटरी (?:कितनी|कितना)(?: (?:है|बची))*', () => ({ action: 'battery' })],
  [`(?:(\\d{1,3}|ek|do|teen|paanch|das|pandrah|bees|tees|एक|दो|तीन|पांच|पाँच|दस|पंद्रह|बीस|तीस) (second|sekand|minute|minat|ghant[ae]|hour|सेकंड|मिनट|घंट[ाे]) (?:ka|का) (?:timer|टाइमर))(?: (?:laga\\w*|set|start|shuru|लगा\\S*|सेट|शुरू))?${DOIT}`, (m) => {
    const s = (HI_NUMBERS[m[1].toLowerCase()] ?? Number(m[1])) * (/^s|^से/iu.test(m[2]) ? 1 : /^m|^मि/iu.test(m[2]) ? 60 : 3600);
    return s >= 1 && s <= 86400 ? { action: 'timer', number: s } : null;
  }],
  [`(?:(kal|कल) )?(?:(subah|savere|dopahar|shaam|sham|raat|सुबह|सवेरे|दोपहर|शाम|रात) )?(?:ko |को |ke |के )?(\\d{1,2})(?:[: .](\\d{2}))? (?:baje|bje|बजे) (?:ka |ke liye |का |के लिए )?(?:alarm(?: (?:laga\\w*|set|लगा\\S*))?|(?:mujhe )?(?:jaga|utha)\\w*|अलार्म(?: (?:लगा\\S*|सेट))?|(?:मुझे )?(?:जगा|उठा)\\S*)${DOIT}`, (m, now) => {
    const wakes = /jaga|utha|जगा|उठा/iu.test(m[0]);
    const half = /^(?:subah|savere|सुबह|सवेरे)$/iu.test(m[2] ?? '') ? 'am' : m[2] ? (/raat|रात/iu.test(m[2]) && Number(m[3]) < 5 ? 'am' : Number(m[3]) === 12 && /raat|रात/iu.test(m[2]) ? 'am' : 'pm') : '';
    if (half && (Number(m[3]) < 1 || Number(m[3]) > 12)) return null;
    return alarm(nextClock(`${m[3]}:${m[4] ?? '00'}${half ? ` ${half}` : ''}`, now, wakes), wakes ? 'Wake up' : '');
  }],
  ['(?:(wifi|wi-fi|bluetooth|display|sound|battery|storage|apps?|location|notifications?|phone) (?:ki |की )?)?(?:settings?|सेटिंग्?स?) (?:khol\\w*|dikha\\w*|open|खोल\\S*|दिखा\\S*)(?: (?:karo|kar do|do|दो))?', (m) => ({ action: 'settings', text: PAGES[(m[1] ?? '').toLowerCase()] ?? 'main' })],
  [`(?:mujhe )?(?!(?:koi|ek|kuch|video|studio)\\b)(?!.* (?:aur|and|phir|और|फिर) )([\\p{L}\\p{M}\\p{N} .'&+-]{2,60}?) (?:gaana|gana|song|गाना)(?: (?:sunao|chala\\w*|baja\\w*|laga\\w*|सुनाओ|चला\\S*|बजा\\S*|लगा\\S*))${DOIT}`, (m) => (/^(?:agla|pichh?la|next|previous|mera|meri|ye|yeh|अगला|पिछला)$/iu.test(m[1].trim()) ? null : { action: 'playthis', text: m[1].trim() })],
  // Last, and only when the phone really has such an app: "open the door" goes to the AI.
  [`(?:mera |meri |zara )?${NAME}(?: ko)? (?:khol\\w*(?: (?:do|dijiye|na))?|open (?:karo|kar do|kardo|kijiye)|chalu karo|खोल\\S*(?: (?:दो|दीजिए))?|ओपन (?:करो|कर दो))`, (m) => ({ action: 'open', text: m[1].trim() })],
  [`(?:open|launch|start) (?:the |my )?${NAME}`, (m) => ({ action: 'open', text: m[1].trim() })],
];

// Not \W: that also strips Hindi letters and vowel signs.
const FILLER = /^[^\p{L}\p{M}\p{N}+]*((hey|ok|okay)\s+)?(ultron[\s,.!]+)?((please|can you|could you)\s+)*|([\s,]+(please|ultron|sir))*[^\p{L}\p{M}\p{N}%]*$/giu;
const ON_PHONE = /\s+(on|in) (my |the |this )?(phone|mobile)$/i;

/** The command *said* is, or null when it is for the AI. *linked*: the PC does these, unless you say "on my phone". */
export function parseCommand(said: string, linked = false, now = new Date()): Command | null {
  const words = said.trim().replace(FILLER, '');
  if (linked && !ON_PHONE.test(words)) return null;
  const text = words.replace(ON_PHONE, '').replace(/[०-९]/g, (d) => String(d.charCodeAt(0) - 0x966)).trim();
  for (const [pattern, act] of RULES) {
    const m = text.match(new RegExp(`^(?:${pattern})$`, 'iu'));
    const command = m && act(m, now);
    if (command) return command;
  }
  return null;
}

/** Does it. What Ultron says, or null when the phone can't (no such app): then the AI gets the sentence. */
export const runCommand = (c: Command): Promise<string | null> =>
  c.action === 'brief' ? brief(c.text ?? '') :
  c.action === 'toofar' ? Promise.resolve('I can set reminders up to 24 hours ahead for now.') :
  invoke<{ said?: string }>('plugin:ultroncommand|run', c).then((r) => r.said || null, () => null);
