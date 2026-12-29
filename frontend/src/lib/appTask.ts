/**
 * "Send Raj a message on WhatsApp", "Instagram par meri last post dikhao": a job in one of your apps. Pilot does it at
 * once, with no switch to tap first. Any app counts that is on your phone, so there is nothing to connect.
 */
import { invoke } from '@tauri-apps/api/core';

let names: { at: number; list: string[] } = { at: 0, list: [] };
/** Your apps, without money and password apps (CommandPlugin.kt leaves those out). They stay on the phone. */
export async function myApps(): Promise<string[]> {
  if (Date.now() - names.at < 5 * 60_000 && names.list.length) return names.list;
  const list = await invoke<{ apps: string[] }>('plugin:ultroncommand|apps').then((r) => r.apps, () => []);
  names = { at: Date.now(), list };
  return list;
}

const ALSO: Record<string, string> = { insta: 'instagram', ig: 'instagram', yt: 'youtube', fb: 'facebook', 'व्हाट्सएप': 'whatsapp', 'व्हाट्सऐप': 'whatsapp', 'वॉट्सऐप': 'whatsapp', 'इंस्टाग्राम': 'instagram', 'इंस्टा': 'instagram', 'यूट्यूब': 'youtube', 'फेसबुक': 'facebook', 'टेलीग्राम': 'telegram', 'गूगल मैप': 'maps', 'मैप': 'maps', 'जीमेल': 'gmail', 'क्रोम': 'chrome', 'कैमरा': 'camera', 'स्पॉटिफाई': 'spotify' };
// Words that are names of apps and ordinary words too: they count only next to "app", "in", "on" or "par".
const PLAIN = /^(?:phone|messages?|contacts?|clock|calendar|camera|photos?|gallery|files?|settings?|notes?|music|video|maps?|drive|weather|news|calculator|recorder|radio|games?|play|translate|assistant|lens|meet|wallet|home|health|browser|internet|email|mail|x)$/i;
const DO =
  /\b(?:open|send|message|text|reply|write|type|post|like|follow|unfollow|search|find|look for|play|watch|show|read|check|call|video call|add|create|make|set|change|turn|switch|book|order|save|download|scroll|go to|tell|share|comment|delete|start|join|invite|khol\w*|bhej\w*|likh\w*|dhoo?nd\w*|dikha\w*|chala\w*|laga\w*|bana\w*|karo|kar do|kardo|padh\w*|batao|bata do|jaa?o|dekh\w*|search karo|daal\w*|bol\w*|hata\w*|dabao)\b|खोल|भेज|लिख|ढूंढ|ढूँढ|दिखा|चला|लगा|बना|करो|कर दो|पढ़|जाओ|देख|डाल|बोल|हटा/iu;
// A question about an app is for the AI: "what is WhatsApp", "how do I…", "Instagram kaise chalate hain".
const ASKING =
  /^(?:what|why|how|who|when|where|which|is|are|does|do (?:i|you|we|they)|did|should|would|explain|tell me (?:about|how|why|what)|kya|kyu\w*|kaise|kaun|kab|kahan)\b|\b(?:kaise|kyu\w*|kya hai|kya hota)\b|^(?:क्या|क्यों|कैसे|कौन)|(?:क्या है|कैसे)/iu;

const words = (s: string) => ` ${s.toLowerCase().replace(/[^\p{L}\p{M}\p{N}]+/gu, ' ').trim()} `;

/** The app this sentence wants something done in, or null when it is a question or names none. */
export function appTask(said: string, apps: string[]): string | null {
  const text = said.trim().replace(/^[^\p{L}\p{M}\p{N}]*(?:(?:hey|ok|okay)\s+)?(?:ultron[\s,.!]+)?(?:(?:please|can you|could you|will you|zara)\s+)*/iu, '');
  if (ASKING.test(text) || !DO.test(text)) return null;
  let t = words(text);
  for (const [short, full] of Object.entries(ALSO)) t = t.split(` ${short} `).join(` ${full} `);
  const hits = apps.filter((name) => {
    const n = words(name);
    if (n.trim().length < 1 || !t.includes(n)) return false;
    return !PLAIN.test(name.trim()) || new RegExp(`(?: in| on| from| to| open)(?: the| my)?${n}|${n}(?:app|par|pe|mein|me|se|kholo|khol|पर|में|से|खोल\\S*) `, 'u').test(t);
  });
  return hits.sort((a, b) => b.length - a.length)[0] ?? null;
}
