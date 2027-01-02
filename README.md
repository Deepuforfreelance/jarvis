# Jarvis

A voice helper for your Windows laptop and your phone. Say "Hey Jarvis", tell it what to do, and watch it work.

Built by **Deepu Anurag**.

[![Watch the launch film](media/preview.jpg)](https://deepuforfreelance.github.io/jarvis/media/jarvis.mp4)

Click the picture to watch the launch film (just under 2 minutes, with sound).

## What it does

**It listens**

- Wakes when you say "Hey Jarvis" or "Jarvis", or press Windows + Shift.
- Stays awake until you say "Jarvis, take rest".
- Understands whispers and slow speech, and tidies up what it heard before it acts.
- Learns the words you use often.
- Lets you write as well: press Ctrl + Alt + J, or click the icon.

**It works on your laptop**

- Opens apps, clicks and types for you, one step at a time.
- Sits at the edge of your screen as a small dark island. When you call it, the island grows smoothly and shows what it hears and does.
- Goes to any corner: drag it there, or say "go to the bottom left corner".
- Takes more words while it works. Say or write them, and they join the job.
- Lets you choose how much it asks: for everything, for an important yes (sending, deleting), or not at all with Full control. Say it, or pick it on the phone.
- Stays awake until you tell it to rest, and starts itself again if it ever stops.
- Learns the names and words you use, so it mishears them less.
- Works with WhatsApp and Gmail, reads your screen, and can watch and hear your videos.
- Runs your own routines from one phrase, such as "Good morning".
- Talks like a friend, and calls you what you like, such as "sir".
- Explains with drawings: steps, bars, shares, lines, comparisons and idea maps. Say "show me how a rainbow forms". The drawing shows on your phone too.
- Sets reminders and timers, and does the last job once more when you say "do that again".

**It remembers**

- Keeps what you ask it to remember, and forgets it when you say so. Right-click the icon to see or change the list.
- Keeps every conversation you have with it, and remembers them, also after a restart. Say "show our chats" to read them, search them, go on with one or delete it, on the laptop or the phone. Say "new chat" to start fresh.
- Has a Memory page on your phone. See what it knows about you, add to it, change it or delete it. Your laptop knows the change at once.
- Reads your earlier Claude chats when they help, if you allow it.
- Knows the plans and notes you wrote, in the folders you choose: Word, Excel, PowerPoint, text and web pages. Papers about banks, loans, identity and passwords are skipped.
- Everything it remembers is kept in files on your laptop. What fits a request goes to Claude with it. Passwords are left out.

**It works with Claude**

- Explains Claude's answers out loud, with pictures and subtitles, in every chat.
- Chat mode sends what you say to your Claude chat. Task mode gets things done on the laptop.
- Picks the right skill for a job.

**It comes with you**

- Has its own app on your phone, with its own icon and suggested chats.
- Shows each real step while your phone connects to the laptop screen or camera, or waits for a screenshot, with the time left. If a step fails, it says which one and why.
- Takes tasks from anywhere, and can be woken or put to rest from the phone.
- Minimise the work and do something else: a small bar follows it, and one tap goes back.
- Keeps your earlier requests, each with a "Do it again" button.
- Shows the work live, sends a screenshot of the laptop, and tells you what is new in your other apps.
- Sends an alert when a job is done or needs your answer.
- Shows your laptop's screen as live video in full size, also while Jarvis works, and lets you look through its camera. Zoom in with two fingers. Only the phone you paired can see them.
- Brings a question in front of everything when it needs you. The rest stays grey until you answer.

**It stays yours**

- Turn off Jarvis's microphone, voice, screen reading, news or camera at any time. This does not touch the microphone for other apps.
- The live screen and the camera picture are encrypted. They go straight from the laptop to the phone; when the networks do not allow that, they pass through your own Supabase project, locked. To find each other, the two ask a free address service of Cloudflare or Google, which sees their internet addresses but never the picture. They are never saved unless you press Save picture, and the laptop shows a red sign for as long as they are on. The live screen hides itself while a password program is open.
- Passwords and payments are always left to you.

## What you need

- Windows 10 or 11
- [Claude Code](https://claude.com/claude-code) and a Claude account
- Google Chrome
- Python 3.12 or newer
- Node.js 22 or newer
- For the phone app: a free [Supabase](https://supabase.com) project and a free [Vercel](https://vercel.com) account

## Your data

Everyone who installs Jarvis starts with an empty one. It holds nothing about the person who built it, and nothing about you is sent to them.

- **You sign in with your own Claude account**, on Claude's own page. Jarvis never sees your password.
- **Nothing of yours is read until you switch it on.** The settings page has a separate switch for your Claude chats, and a list for the folders with your notes.
- **What it learns stays on your computer**, in `.claude\nova-voice`. Only the few lines that fit a request go to your own Claude account with it.
- **Another account gets another memory.** When someone else signs in to Claude, Jarvis stops using what it knows and asks who is there.
- **"Forget everything"** on the same page deletes all it learned. Your chats and files stay.

Passwords, card numbers and email addresses are taken out of what it reads. That works by rules, so it can miss one: do not give it folders with secrets.

If you change the code and share it, run `python laptop/voice/test_clean.py` first. It looks for keys, addresses and personal files.

## Set it up on your laptop

Open PowerShell in the folder where you downloaded this, then run:

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1
```

Add `-StartWithWindows` if you want Jarvis to be ready each time you turn on or restart the laptop and sign in. To stop that later, run `Unregister-ScheduledTask Jarvis` in PowerShell and delete the `Jarvis` shortcut from the Startup folder.

After the install, Jarvis starts and its settings page opens:

1. Sign in with your Claude account.
2. Choose your name, a voice, what Jarvis may read and how much it asks. Allow the microphone.
3. Start Claude Code again, so Jarvis also speaks in your chats.
4. Say "Hey Jarvis".

To come back to the page, right-click the island and choose "Settings and sign-in". To start Jarvis by hand, open the `Jarvis` shortcut in the folder `.claude\nova-voice`, inside your user folder.

To get a newer version later, download it and run the same command with `-Update`.

## Set up the phone app

1. Make a free project in Supabase. Copy its address and its **public** key.
2. Run this with your own values:

   ```powershell
   node phone/setup.mjs --db https://YOURS.supabase.co --key YOUR_PUBLIC_KEY --email you@example.com
   ```

3. In Supabase, open the SQL Editor, paste the file `phone/private/database.sql` and run it.
4. In Supabase, add one user with your email and a strong password. Then turn off new sign-ups.
5. Run `python phone/web/build.py live` and upload the folder `phone/web/dist-live` to Vercel, with the two settings from `phone/private/vercel-settings.txt`.
6. Run `node phone/setup.mjs --app https://your-address.vercel.app`, then start Jarvis again.
7. Open the address on your phone, sign in, and choose "Add to Home screen".

Never share the folder `phone/private`. Git already ignores it.

## Good to know

- **Where your words go.** Hearing uses Chrome's speech service, from Google. The voice uses Microsoft's online voices, through edge-tts. What you ask Claude goes to your own Claude account. The phone app uses your own database.
- **What it costs.** Jarvis is free. It uses your Claude account, so it counts towards your Claude limits.
- **It can make mistakes.** It clicks on a real screen, so watch it the first few times. The question before sending or deleting is there for that reason.
- **Watching videos** needs two extra parts, which the installer does not add: ffmpeg and a Whisper speech model, both in `~/.claude/nova-voice/video`.
- **The laptop has to be on**, online and unlocked for tasks from the phone.
- Inside the code Jarvis is still called "nova", its first name.

## Tests

```powershell
npm install
python phone/web/build.py test
python phone/web/test/run.py
python laptop/voice/test_second.py
python laptop/voice/test_ears.py
python laptop/voice/test_setup.py
python laptop/voice/test_talks.py
python laptop/voice/test_memory.py
python laptop/voice/test_clean.py
```

The tests use made-up names and a database that lives only in memory. The live screen and camera need a real laptop, so it is not part of these tests.

## Licence

MIT, © 2026 Deepu Anurag. See [LICENSE](LICENSE). Parts made by others are listed in [THIRD-PARTY.md](THIRD-PARTY.md).

This is a personal project. It is not made or approved by Anthropic, Google, Microsoft or Marvel.
