import { expect, it } from 'vitest';
import { appTask } from './appTask';

const APPS = ['WhatsApp', 'WhatsApp Business', 'Instagram', 'YouTube', 'YouTube Music', 'Maps', 'Phone', 'Messages', 'Zomato', 'CapCut', 'X', 'Notes'];
it.each([
  ['send Raj a message on WhatsApp saying I am late', 'WhatsApp'],
  ['WhatsApp par Raj ko message bhejo', 'WhatsApp'],
  ['whatsapp business par Asha ko hello bhejo', 'WhatsApp Business'],
  ['insta pe meri last post dikhao', 'Instagram'],
  ['यूट्यूब पर मेरी वीडियो दिखाओ', 'YouTube'],
  ['open YouTube and search for lo-fi', 'YouTube'],
  ['open maps and find a petrol pump', 'Maps'],
  ['Zomato kholo aur pizza dhoondo', 'Zomato'],
  ['CapCut kholo aur naya project banao', 'CapCut'],
  ['write milk in Notes', 'Notes'],
])('%s', (said, app) => expect(appTask(said, APPS)).toBe(app));
it.each([
  'what is WhatsApp', 'Instagram kaise chalate hain', 'how do I send a message on WhatsApp', 'tell me about YouTube', 'make notes of what I say', 'my phone is slow, make it faster', 'find x in this sum', 'plan my day', 'send a message to Raj',
])('for the AI: %s', (said) => expect(appTask(said, APPS)).toBeNull());
