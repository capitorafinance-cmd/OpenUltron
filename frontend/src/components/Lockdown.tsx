import { useState } from 'react';
import { OctagonX, ShieldAlert } from 'lucide-react';
import { useEscTwice, useLockdown, type Released } from '../lib/lockdown';
import { onNativePhone, onPhone } from '../lib/phone';

const WHY: Partial<Record<Released, string>> = {
  kept: 'Still locked.',
  pc: 'Only the PC itself can release it: press Release there.',
};

/** The red bar while everything is stopped. Its button is the only way out besides `ultron lockdown off` on the PC. */
export function LockdownBar() {
  const { locked, release } = useLockdown();
  const [note, setNote] = useState('');
  if (!locked) return null;
  return (
    <div role="alert" style={onPhone() ? { ...BAR, top: 'calc(max(env(safe-area-inset-top), 36px) + 68px)' } : BAR}>
      <ShieldAlert size={20} aria-hidden style={{ flex: 'none' }} />
      <span style={{ flex: 1, minWidth: 0 }}>
        <b>Lockdown.</b> {note || (onNativePhone() ? 'Ultron does nothing on this phone.' : 'Ultron does nothing on the PC.')}
      </span>
      <button type="button" style={BUTTON} onClick={() => void release().then((r) => setNote(WHY[r] ?? ''))}>
        Release
      </button>
    </div>
  );
}

/** For every page on the PC: the bar, and Esc twice. In the phone app the HUD has its own button. */
export function LockdownGuard() {
  const { locked, lock } = useLockdown();
  const [failed, setFailed] = useState(false);
  useEscTwice(() => {
    if (!onPhone() && !locked) void lock().then((ok) => setFailed(!ok));
  });
  return (
    <>
      <LockdownBar />
      {failed && !locked && (
        <div role="alert" style={BAR}>
          <OctagonX size={20} aria-hidden style={{ flex: 'none' }} />
          <span style={{ flex: 1 }}>Lockdown could not be switched on: the server didn’t answer. Close Ultron to stop it.</span>
          <button type="button" style={BUTTON} onClick={() => setFailed(false)}>Close</button>
        </div>
      )}
    </>
  );
}

const BAR: React.CSSProperties = {
  position: 'fixed', zIndex: 9999, top: 'max(env(safe-area-inset-top), 8px)', left: 12, right: 12, maxWidth: 720, margin: '0 auto',
  display: 'flex', alignItems: 'center', gap: 12, padding: '8px 8px 8px 16px', borderRadius: 28,
  background: '#8f0d14', border: '1px solid #f5b942', color: '#fff', font: '500 15px/1.35 system-ui, sans-serif', boxShadow: '0 10px 40px rgba(0,0,0,.6)',
};
const BUTTON: React.CSSProperties = { flex: 'none', minHeight: 44, padding: '0 20px', border: 0, borderRadius: 22, background: '#fff', color: '#5c060b', font: '600 15px system-ui, sans-serif', cursor: 'pointer' };
