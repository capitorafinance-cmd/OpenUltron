/**
 * Hides secrets in what you say before it goes to a cloud AI: keys and tokens, card numbers, one-time codes, PINs and
 * passwords, PAN, UPI IDs and Aadhaar numbers. Plain patterns, no library: the same rules as ultron_safety.py and
 * indian_ids.py on the PC, and IndianIds.kt in Pilot. Gemma runs on the phone, so it gets your words as they are.
 */
export const HIDDEN = '[hidden]';

const SECRETS = [
  /-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)/g,
  /\b(?:sk|rk|pk)-[A-Za-z0-9_-]{16,}/g,
  /\bnvapi-[A-Za-z0-9_-]{20,}/g,
  /\b(?:ghp|gho|ghu|ghs|github_pat)_[A-Za-z0-9_]{20,}/g,
  /\bhf_[A-Za-z0-9]{20,}/g,
  /\bAKIA[0-9A-Z]{16}\b/g,
  /\bAIza[0-9A-Za-z_-]{35}/g,
  /\bAQ\.[A-Za-z0-9_-]{30,}/g,
  /\bxox[abpr]-[A-Za-z0-9-]{10,}/g,
  /\b\d{8,10}:AA[A-Za-z0-9_-]{30,}/g,
  /\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}/g,
];
const LABELLED = /\b(password|passcode|passwd|pwd|(?:atm |upi |card |m)?pin|cvv|cvc|secret|api[ _-]?key|access[ _-]?token|auth[ _-]?token)(\s*(?:is|:|=|hai)\s*)([^\s&,]+)|(पासवर्ड|पिन)(\s*(?:है|:|=)?\s*)([A-Za-z0-9@#$%!]{3,})/giu;
const PIN_HI = /\b(password|pin|otp)(\s+)([A-Za-z0-9@#$%!]{4,})(\s+(?:hai|है))/giu; // "mera pin 4821 hai"
const CARD = /(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)/g;
const PAN = /(?<![A-Za-z0-9])[A-Z]{3}[ABCFGHJLPTK][A-Z]\d{4}[A-Z](?![A-Za-z0-9])/g;
const PAN_SAID = /(\bpan\b(?:\s*(?:card|number|no\.?|is|:|-|=|hai|ka))*\s*)([a-z]{5}[ -]?\d{4}[ -]?[a-z])(?![a-z0-9])/gi;
const BANKS =
  'upi|ybl|ibl|axl|apl|yapl|rapl|okaxis|okhdfcbank|okicici|oksbi|paytm|ptaxis|ptyes|ptsbi|pthdfc|pz|waaxis|wahdfcbank|waicici|wasbi|axisb|axisbank|barodampay|boi|cnrb|cboi|citi|dbs|dlb|fam|fbl|federal|freecharge|hdfcbank|hdfcbankjd|hsbc|icici|idbi|idfcbank|idfcfirst|ikwik|indianbank|indus|jio|jupiteraxis|kbl|kotak|kvb|mahb|naviaxis|obc|payzapp|pingpay|pnb|psb|rbl|sbi|sib|slc|superyes|tapicici|timecosmos|uco|unionbank|uboi|yesbank|yesg|yespay|abfspay|airtel|postbank';
const UPI = new RegExp(`(?<![A-Za-z0-9._-])[A-Za-z0-9][A-Za-z0-9._-]{1,255}@(?:${BANKS})(?![A-Za-z0-9_-]|\\.[A-Za-z0-9])`, 'gi');
const UPI_SAID = /(\b(?:upi|vpa|bhim)\b(?:\s*(?:id|address|is|:|-|=|hai|ka))*\s*)([A-Za-z0-9._-]{2,256}@[A-Za-z][A-Za-z0-9]{1,63})(?![A-Za-z0-9_-]|\.[A-Za-z0-9])/gi;
const AADHAAR = /(?<![\d.])(?<!\d[ -])[2-9]\d{3}([ -])\d{4}\1\d{4}(?![ -]?\d)/g;
const AADHAAR_PLAIN = /(?<![A-Za-z0-9_.])[2-9]\d{11}(?![A-Za-z0-9_])/g;
const AADHAAR_SAID = /((?:\b(?:aa?dh?aa?r|uidai?|vid)\b|आधार)[^\d\n]{0,24})(\d(?:[ -]?\d){11})(?!\d)/gi;
const CODE = String.raw`(?:otp|one[- ]time (?:password|passcode|code)|verification code|security code|login code|(?:upi|atm|card)[ -]?pin)\b|ओटीपी`;
const CODE_FIRST = new RegExp(String.raw`(?<![\d.,₹$-])(?:\d{3}[ -]?\d{3}|\d{4,8})(?!\d|[.,]\d)(?=\s*(?:is|as|:|-|hai|है)?\s*(?:your|the|my|aapka|apka|आपका)?\s*(?:[A-Za-z]{2,20}\s+){0,2}(?:${CODE}))`, 'gi');
const CODE_AFTER = /((?:\b(?:otp|one[- ]time (?:password|passcode|code)|verification code|security code|login code|(?:upi|atm|card|m)[ -]?pin|cvv|cvc)\b|ओटीपी|पिन)[^\d\n]{0,16})(\d{3}[ -]\d{3}|\d{3,8})(?!\d)/gi;

const D = ['0123456789', '1234067895', '2340178956', '3401289567', '4012395678', '5987604321', '6598710432', '7659821043', '8765932104', '9876543210'];
const P = ['0123456789', '1576283094', '5803796142', '8916043527', '9453126870', '4286573901', '2793806415', '7046913258'];
/** Aadhaar's last digit checks the others. */
export function verhoeff(digits: string): boolean {
  let c = 0;
  [...digits].reverse().forEach((ch, i) => (c = Number(D[c][Number(P[i % 8][Number(ch)])])));
  return c === 0;
}
function luhn(digits: string): boolean {
  let sum = 0;
  [...digits].reverse().forEach((ch, i) => {
    const n = Number(ch) * (i % 2 ? 2 : 1);
    sum += n > 9 ? n - 9 : n;
  });
  return sum % 10 === 0;
}

export function scrub(text: string): string {
  if (!text) return text;
  let t = text;
  for (const s of SECRETS) t = t.replace(s, HIDDEN);
  t = t.replace(LABELLED, (_, a, b, _c, d, e) => (a ?? d) + (b ?? e) + HIDDEN).replace(PIN_HI, `$1$2${HIDDEN}$4`);
  t = t.replace(PAN, HIDDEN).replace(PAN_SAID, `$1${HIDDEN}`);
  if (t.includes('@')) t = t.replace(UPI, HIDDEN).replace(UPI_SAID, `$1${HIDDEN}`);
  t = t.replace(AADHAAR, HIDDEN).replace(AADHAAR_PLAIN, (m) => (verhoeff(m) ? HIDDEN : m)).replace(AADHAAR_SAID, `$1${HIDDEN}`);
  t = t.replace(CARD, (m) => (luhn(m.replace(/\D/g, '')) ? HIDDEN : m));
  return t.replace(CODE_FIRST, HIDDEN).replace(CODE_AFTER, `$1${HIDDEN}`);
}

/** The same for a whole conversation. Pictures stay as they are: you chose to show them. */
export const scrubMessages = <M extends { content?: unknown }>(messages: M[]): M[] =>
  messages.map((m) => {
    if (typeof m.content === 'string') return { ...m, content: scrub(m.content) };
    if (Array.isArray(m.content)) return { ...m, content: m.content.map((p) => (typeof p?.text === 'string' ? { ...p, text: scrub(p.text) } : p)) };
    return m;
  });
