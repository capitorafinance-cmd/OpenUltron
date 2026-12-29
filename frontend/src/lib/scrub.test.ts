import { expect, it } from 'vitest';
import { HIDDEN, scrub, scrubMessages, verhoeff } from './scrub';

it.each([
  ['my card is 4111 1111 1111 1111 ok', `my card is ${HIDDEN} ok`],
  ['PAN ABCPL1234C', `PAN ${HIDDEN}`],
  ['mera pan number abcpl1234c hai', `mera pan number ${HIDDEN} hai`],
  ['send 200 to asha.k@okhdfcbank', `send 200 to ${HIDDEN}`],
  ['meri upi id hai asha@newbank', `meri upi id hai ${HIDDEN}`],
  ['aadhaar 2341 2341 2346', `aadhaar ${HIDDEN}`],
  ['mera aadhaar number 234123412347 hai', `mera aadhaar number ${HIDDEN} hai`],
  ['number 234123412346', `number ${HIDDEN}`],
  ['482913 is your OTP', `${HIDDEN} is your OTP`],
  ['OTP 4829 aaya hai', `OTP ${HIDDEN} aaya hai`],
  ['ओटीपी 482913', `ओटीपी ${HIDDEN}`],
  ['my password is hunter2', `my password is ${HIDDEN}`],
  ['mera pin 4821 hai', `mera pin ${HIDDEN} hai`],
  [`key nvapi-${'a'.repeat(40)}`, `key ${HIDDEN}`],
  [`AIza${'b'.repeat(35)}`, HIDDEN],
])('hides: %s', (said, want) => expect(scrub(said)).toBe(want));

it.each([
  'mail asha@gmail.com about it', 'call 9876543210', 'views 1284913000 in 2026', 'order 234123412347', 'the year 2026 was good', 'pin this message to the top', 'play Kesariya at 7:30', 'meeting on 12/01/2027 at 1030', 'price is ₹123456', 'what is a pan card',
])('keeps: %s', (said) => expect(scrub(said)).toBe(said));

it('knows a real Aadhaar number by its last digit', () => {
  expect(verhoeff('234123412346')).toBe(true);
  expect(verhoeff('234123412340')).toBe(false);
});

it('cleans a whole conversation and leaves pictures', () => {
  const image = { type: 'image_url', image_url: { url: 'data:x' } };
  expect(scrubMessages([{ role: 'user', content: 'PAN ABCPL1234C' }, { role: 'user', content: [{ type: 'text', text: 'OTP 482913' }, image] }])).toEqual([
    { role: 'user', content: `PAN ${HIDDEN}` },
    { role: 'user', content: [{ type: 'text', text: `OTP ${HIDDEN}` }, image] },
  ]);
});
