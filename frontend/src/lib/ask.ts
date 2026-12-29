/** One question to the AI that answers you now, as a whole text: for the video helper and the team, which need it all at once. */
import { authHeaders } from './api';
import { answer, gemmaState, pcKeys, routes, why } from './brain';
import { hub, isSynced, loadLink, onNativePhone } from './phone';

export async function askAi(system: string, user: string, signal: AbortSignal, most = 900): Promise<string> {
  const messages = [{ role: 'system', content: system }, { role: 'user', content: user }];
  const reasons: string[] = [];
  if (onNativePhone()) {
    const ready = (await gemmaState()).state === 'ready';
    for (const route of routes(loadLink(), pcKeys(), messages, null, ready, { temperature: 0.7, max_tokens: most })) {
      try {
        let out = '';
        for await (const part of answer(route, messages, null, signal)) out += part;
        out = out.replace(/<think>[\s\S]*?(<\/think>|$)/g, '').trim();
        if (out) return out;
        reasons.push(`${route.name} had no answer.`);
      } catch (e) {
        signal.throwIfAborted();
        reasons.push(why(route.name, e));
      }
    }
  }
  if (isSynced()) {
    const r = await fetch(`${hub()}/v1/ultron/reply`, {
      method: 'POST',
      headers: authHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ conversation_id: 'studio', messages }),
      signal,
    });
    const text = r.ok ? String((await r.json()).text ?? '').trim() : '';
    if (text) return text;
    reasons.push(`The PC had no answer (${r.status}).`);
  }
  throw new Error([...new Set(reasons)].join(' ') || 'I need a brain first: add a free AI key in Settings, AI and keys.');
}
