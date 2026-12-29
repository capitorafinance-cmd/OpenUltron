# Lockdown (emergency stop)

One switch that stops everything Ultron can do. It holds across restarts, until a
person releases it.

## Switch it on

| Where | How |
|-------|-----|
| PC, in the HUD | Press **Esc twice**, press **Lockdown**, or say "lockdown", "emergency stop" or "sab band karo" |
| PC, in a terminal | `ultron lockdown on` |
| Android | The red **STOP** button at the top of the app, the **Ultron STOP** tile in Quick Settings, or say "lockdown" |

While PC Pilot is driving, Esc twice anywhere stops that run. In the HUD it is the
full Lockdown.

## What it stops

- every tool of every agent, on every route: voice, chat, API, MCP, the scheduler,
  Telegram and the other channels
- approvals: open questions are answered with no, and an approval given earlier no
  longer counts
- Pilot on the PC, in the middle of a word if need be
- every request to the server that would change or start something (HTTP 423)

Ultron can still talk. On Android it stops Pilot, taught tasks, phone commands and
sharing on the phone.

## Release it

Only a person at the device can: **Release** in the red bar
(Android asks once more), or `ultron lockdown off` in a terminal. Ultron can't, whatever it hears or reads, and a
paired phone can switch the PC's Lockdown on but not off.

The state is in `lockdown.json` in the config folder. If that file is damaged,
Ultron stays locked.
