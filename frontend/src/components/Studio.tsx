import { useState } from 'react';
import { Clapperboard, Copy, Film, Scissors, Share2, Sparkles, VolumeX } from 'lucide-react';
import { copyText, describe, editVideo, fullText, latestVideo, pickVideo, setDraft, stopEdit, studioError, useStudio, writeDraft, type Edit, type Kind } from '../lib/creator';

/** The video studio by hand. Everything here also works by voice (lib/creator.ts). */
export function Studio({ onShare }: { onShare: (app: string) => void }) {
  const { video, draft, busy } = useStudio();
  const [from, setFrom] = useState('');
  const [to, setTo] = useState('');
  const [words, setWords] = useState('');
  const [topic, setTopic] = useState(draft?.topic ?? '');
  const [note, setNote] = useState('');
  const [writing, setWriting] = useState(false);
  const run = (job: () => Promise<unknown>, done = '') => {
    setNote('');
    job().then(() => setNote(done), (e) => setNote(studioError(e)));
  };
  const edit = (e: Edit) => run(() => editVideo(e), 'Done. The new video is in your gallery, the original is untouched.');
  const cut = () => {
    const [a, b] = [Number(from || 0), Number(to || 0)];
    if (!(a >= 0) || !(b >= 0) || (!a && !b) || (b > 0 && b <= a)) return setNote('Enter the seconds: from, and to.');
    edit({ ...(a && { from: a }), ...(b && { to: b }) });
  };
  const write = (kind: Kind) => {
    if (!topic.trim()) return setNote('What is the video about?');
    setWriting(true);
    run(() => writeDraft(kind, topic.trim(), new AbortController().signal).finally(() => setWriting(false)));
  };
  const off = !!busy || writing;

  return (
    <div className="st">
      <style>{CSS}</style>
      <section>
        {video ? (
          <div className="st-video">
            {video.picture ? <img src={video.picture} alt="" /> : <Film size={40} aria-hidden />}
            <p><b>{video.name}</b><br />{describe(video)}</p>
          </div>
        ) : (
          <p className="ph-empty">Pick a video, or say “edit my last video”.</p>
        )}
        <div className="st-row">
          <button disabled={off} onClick={() => run(pickVideo)}><Film size={18} aria-hidden /> Pick a video</button>
          <button disabled={off} onClick={() => run(latestVideo)}><Clapperboard size={18} aria-hidden /> My last one</button>
        </div>
      </section>
      {busy && <p className="st-note" role="status">{busy}…{busy.startsWith('Editing') && <button className="st-stop" onClick={() => void stopEdit()}>Stop</button>}</p>}
      {note && <p className="st-note" role="status">{note}</p>}

      {video && (
        <section>
          <h3>Edit</h3>
          <div className="st-row">
            <button disabled={off} onClick={() => edit({ shape: 'vertical' })}>Vertical 9:16</button>
            <button disabled={off} onClick={() => edit({ shape: 'fit' })}>9:16, whole picture</button>
            <button disabled={off} onClick={() => edit({ mute: true })}><VolumeX size={18} aria-hidden /> Mute</button>
          </div>
          <div className="st-line">
            <label>From (seconds)<input inputMode="decimal" value={from} onChange={(e) => setFrom(e.target.value)} placeholder="0" /></label>
            <label>To (seconds)<input inputMode="decimal" value={to} onChange={(e) => setTo(e.target.value)} placeholder="end" /></label>
            <button disabled={off} onClick={cut} aria-label="Cut"><Scissors size={20} /></button>
          </div>
          <div className="st-line">
            <label>Text on the video<input value={words} maxLength={72} onChange={(e) => setWords(e.target.value)} placeholder={draft?.hook || 'Your hook'} /></label>
            <button disabled={off || !(words.trim() || draft?.hook)} onClick={() => edit({ words: words.trim() || draft!.hook })}>Write</button>
          </div>
        </section>
      )}

      <section>
        <h3>Title, caption, hashtags</h3>
        <div className="st-line">
          <label>What is the video about?<input value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="Chai ka asli raaz" /></label>
        </div>
        <div className="st-row">
          <button disabled={off} onClick={() => write('youtube')}><Sparkles size={18} aria-hidden /> For YouTube</button>
          <button disabled={off} onClick={() => write('instagram')}><Sparkles size={18} aria-hidden /> For Instagram</button>
        </div>
        {writing && <p className="st-note" role="status">Writing…</p>}
        {draft && (
          <div className="st-draft">
            {draft.kind === 'youtube' && <label>Title<input value={draft.title} maxLength={100} onChange={(e) => setDraft({ ...draft, title: e.target.value })} /></label>}
            <label>Hook<input value={draft.hook} onChange={(e) => setDraft({ ...draft, hook: e.target.value })} /></label>
            <label>{draft.kind === 'youtube' ? 'Description' : 'Caption'}<textarea rows={5} value={draft.text} onChange={(e) => setDraft({ ...draft, text: e.target.value })} /></label>
            <label>Hashtags<input value={draft.tags} onChange={(e) => setDraft({ ...draft, tags: e.target.value })} /></label>
            <div className="st-row">
              <button onClick={() => run(() => copyText(draft.kind === 'youtube' ? `${draft.title}\n\n${fullText(draft)}` : fullText(draft)), 'Copied.')}><Copy size={18} aria-hidden /> Copy</button>
              <button onClick={() => setDraft(null)}>Clear</button>
            </div>
          </div>
        )}
      </section>

      {video && (
        <section>
          <h3>Hand it over</h3>
          <div className="st-row">
            {['YouTube', 'Instagram', 'WhatsApp'].map((app) => <button key={app} disabled={off} onClick={() => onShare(app)}>{app}</button>)}
            <button disabled={off} onClick={() => onShare('')}><Share2 size={18} aria-hidden /> Another app</button>
          </div>
          <p className="st-hint">This opens the other app with your video. Nothing is posted until its last button is pressed.</p>
        </section>
      )}
    </div>
  );
}

const CSS = `
.st{display:flex;flex-direction:column;gap:22px}
.st section{display:flex;flex-direction:column;gap:12px}
.st h3{margin:0;font:500 17px "Geist Variable",sans-serif}
.st .ph-empty{margin:12px auto}
.st-video{display:flex;gap:14px;align-items:center}.st-video img{width:96px;max-height:120px;object-fit:contain;border-radius:12px;background:#000}
.st-video p{margin:0;min-width:0;font-size:15px;line-height:1.5;overflow-wrap:anywhere;color:var(--muted)}.st-video b{color:var(--text);font-weight:500}
.st-row{display:flex;flex-wrap:wrap;gap:8px}
.st button{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:48px;padding:0 18px;border:1px solid var(--edge);border-radius:24px;background:var(--glass);color:var(--text);font:500 15px "Geist Variable",sans-serif}
.st button:disabled{opacity:.45}
.st-line{display:flex;gap:8px;align-items:flex-end}.st-line label,.st-draft label{flex:1;min-width:0;display:flex;flex-direction:column;gap:6px;font-size:14px;color:var(--muted)}
.st input,.st textarea{width:100%;min-width:0;box-sizing:border-box;min-height:48px;padding:12px 14px;border:1px solid var(--edge);border-radius:16px;background:#1d0b0b;color:var(--text);font:400 16px/1.4 "Geist Variable",sans-serif}
.st-draft{display:flex;flex-direction:column;gap:12px}
.st-note{display:flex;align-items:center;gap:12px;margin:0;padding:12px 16px;border-radius:16px;background:var(--glass);font-size:15px;line-height:1.45}
.st-stop{margin-left:auto}.st-hint{margin:0;font-size:14px;line-height:1.45;color:var(--muted)}
`;
