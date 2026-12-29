# Videos, shortcuts and the team

Three things Ultron does on the PC, by voice in the HUD. Each can be switched off in the HUD's tool menu, and [Lockdown](lockdown.md) stops them all.

## Videos

Say "find my latest video", then for example "make number one vertical and keep the first 30 seconds".

- It cuts, reshapes (9:16, 9:16 with the whole picture, 1:1, 16:9), mutes, and writes a short text on the picture.
- It tells you what it will do and starts after your yes. The new file is in `Videos/Ultron`, and the original isn't touched.
- It needs [ffmpeg](https://ffmpeg.org): `winget install Gyan.FFmpeg` on Windows, `brew install ffmpeg` on a Mac.
- It never uploads. For titles and captions, ask for a draft, for example "write a YouTube title and description about street food".

On the phone it is the **Studio**, with no ffmpeg: see the [Android guide](../getting-started/android.md#make-and-post-a-video).

## Your own shortcuts

Write programs you want to start by voice in `shortcuts.json` in Ultron's config folder (`~/.openjarvis`): a name, then the program and its arguments as a list.

```json
{
  "stream": ["C:\\Program Files\\obs-studio\\bin\\64bit\\obs64.exe", "--startreplaybuffer"],
  "backup": ["powershell", "-File", "C:\\scripts\\backup.ps1"]
}
```

Then say "run the backup shortcut". Ultron reads out the full command and waits for your yes, every time. It has no tool that writes this file, and banking, payment and password apps are refused.

The program runs with your own rights. Don't put a script there that you haven't read.

## The team

"Ask the team to plan a YouTube channel about street food": a Researcher looks it up on the web, an Architect makes the plan, and a Reviewer corrects it. It is the [`swarm` agent](agents.md#swarmagent) on the AI your PC uses, and takes three model calls. The team only thinks and writes: it can't act.
