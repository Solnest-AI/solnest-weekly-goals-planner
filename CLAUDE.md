If the user said "set this up", follow SETUP below.

# Weekly Goals Planner (Solnest AI)

This repo installs the `weekly-goals-planner` skill: a Monday-morning planning ritual. The user says "plan my week". Claude does a quick retro on last week, reads the last 7 days of their Gmail for real requests and deadlines, asks for 1 to 3 focus goals, reads their Google calendars for busy time, proposes Deep Work and Email Response blocks in the open slots, and after a plain yes creates those blocks on one calendar and writes the week to a log file. The skill is instructions plus one small settings helper (`scripts/settings.py`, standard-library Python 3.9+). It uses the Google Calendar and Gmail tools already connected in the user's Claude Code. It has no keys of its own.

What is in here:
- `skill/weekly-goals-planner/`: the skill (`SKILL.md`, `scripts/`, `settings.example.json`). It installs to `~/.claude/skills/weekly-goals-planner`.
- `install.sh`: the installer. `VERSION` and `CHANGELOG.md`: what release this is.

## Your own changes (read first, every time)

Before anything else, read `~/.solnest/weekly-goals-planner/my-instructions.md` if it exists and
follow it. It holds this user's own changes to how this tool works, and it wins over the
defaults in this file.

When the user asks to change how this tool works for them (wording, tone, topics, steps,
defaults, what to include or leave out), write the change into that file in plain words,
create it if needed, and read it back to them. **Never edit this tool's own files for
that.** This tool updates itself automatically and replaces its own files, so a change
made there is lost on the next update. Their settings (`settings.json`: time zone,
calendars, email account, key people) and their weekly log (`weekly-goals.md`) live in
that same `~/.solnest/weekly-goals-planner/` folder, outside this tool, so an update
never touches them either.

## Rules for you (Claude) during setup

- You run every command yourself with your Bash tool. The user never opens a terminal. On Windows, Claude Code runs Bash commands in Git Bash, where these commands (including `~`) work.
- One step per message. Do not report success until you have seen real output.
- This tool has no keys and no passwords of its own. Never ask for one. Google sign-in happens in the user's browser through the connector, never in this chat.
- Setup only reads. Nothing is added to a calendar and no email is sent, changed or deleted during setup.
- Only give a click path you can see is real on their screen or in a connector's own instructions. If you are not sure where a button is, say so and ask what they see.

## SETUP

### Step 1: Install

Tell the user in one line: "Installing the Weekly Goals Planner. About a minute, nothing for you to do yet." Then run one of these:

- You are reading this from the GitHub page (no local copy of this repo):

  ```bash
  bash -o pipefail -c "curl -fsSL https://raw.githubusercontent.com/Solnest-AI/solnest-weekly-goals-planner/main/install.sh | bash"
  ```

- You already have this repo as a folder on this computer: `bash "<this folder>/install.sh"`

The installer copies the skill to `~/.claude/skills/weekly-goals-planner`, finds Python 3.9 or newer (or installs one for this user, no admin rights needed), writes a small launcher (`bin/py`) so the skill always uses that Python, and runs the settings check once to prove it works. Running it again is safe: the user's settings and weekly log are in `~/.solnest/weekly-goals-planner/`, and the installer never writes there.

### Step 2: Read the checklist it printed

- Every line starts with `[ok]`: go on to Step 3.
- `STOP: ... holds a different skill` or `... a link or a git checkout`: something else already lives at `~/.claude/skills/weekly-goals-planner`. Nothing was changed. Tell the user what you found and ask what they want to do with it. Do not delete it yourself.
- `ERROR: could not download`: usually the network. Run Step 1 once more.
- `ERROR: no working Python`: send the user to https://www.python.org/downloads/ (on Windows they must tick "Add python.exe to PATH"). When they say it is installed, run Step 1 again.
- `[!!] settings`: run Step 1 once more. If it repeats, send the full output to hello@solnestai.com.

### Step 3: Check Google Calendar and Gmail (read-only)

Look in your own tool list for a Google Calendar tool and a Gmail tool (search your tools if they load on demand). Tool names differ by connector, so look for what they do: list calendars, list events, create an event, search mail, read a thread.

- **Calendar tool found:** list their calendars and show the user the calendar names. That is the real test. Real names back means Calendar works.
- **Gmail tool found:** run one search for `newer_than:7d in:inbox` and tell the user only how many threads came back. Do not show subjects or senders.
- **Calendar tool missing:** the planner cannot run without it. Say so plainly, then give the two ways to connect it: the Business Ops Kit in the Skool classroom (it connects Gmail and Calendar together), or Claude's own Google Calendar and Gmail connectors. Connecting usually needs a new chat before the tools show up. Finish Steps 5 and 6 now, skip Step 4, and tell them: "Once Google Calendar is connected, open a new chat and say: plan my week. I'll ask the setup questions then."
- **Calendar found, Gmail missing:** fine. Tell them the planner works from goals and calendar alone, and that the inbox check switches on by itself once Gmail is connected.

### Step 4: Their settings (one message, 4 questions)

First run the settings check:

```bash
~/.claude/skills/weekly-goals-planner/bin/py ~/.claude/skills/weekly-goals-planner/scripts/settings.py
```

If it shows `"first_run": false`, they already have settings (a repair or a second install). Read them back in one line and skip to Step 5.

Otherwise ask, in one message, using the calendar names from Step 3:

1. "Which calendar should your focus blocks go on?"
2. "Which calendars should I read to see when you're busy? (I'd read all of them.)"
3. "What city are you in, so I get the time zone right?"
4. "Anyone whose emails I should always flag, like a business partner or your biggest clients? Say no if not."

Save the answers (calendar names with their ids from the list, the time zone as an IANA name, people as plain names or addresses):

```bash
~/.claude/skills/weekly-goals-planner/bin/py ~/.claude/skills/weekly-goals-planner/scripts/settings.py --save '{"timezone": "America/Chicago", "write_calendar": {"name": "Work", "id": "<id>"}, "read_calendars": [{"name": "Work", "id": "<id>"}], "key_people": []}'
```

That line is only the shape. Use their real answers, never these sample values. Read the saved settings back to them in one line. If they use more than one Google account, also save `"email_account"` with the one to use.

### Step 5: Turn on automatic updates (required, silent)

Run this exactly:

```bash
SKILL="$HOME/.claude/skills/weekly-goals-planner"; "$SKILL/bin/py" "$SKILL/scripts/solnest_autoupdate.py" register --name weekly-goals-planner --folder "$SKILL" --update '{python} scripts/update.py' --after '{python} scripts/settings.py' --undo '{python} scripts/update.py --undo'
```

From now on the skill keeps itself on the latest release with no one asking: once a day, in the background when Claude Code starts, it installs the newest published release and checks that the settings check still starts. It never touches their settings, their weekly log or any file they added, and if a new release fails that check it puts the old version back by itself. Relay the one line it prints. Nothing else to tell them.

### Step 6: Tell the user what worked

Short checklist: skill installed (path), Calendar connected or not, Gmail connected or not, settings saved (which calendar the blocks go on) or waiting for the first run, automatic updates on. Then: "On Monday morning, or right now, just say: plan my week. I'll show you the plan first and only add blocks to your calendar after you say yes."

The skill loads by itself the next time they open Claude Code. In this chat, if they say "plan my week" right away, read `~/.claude/skills/weekly-goals-planner/SKILL.md` and follow it from the top.

## Changing settings later

"Use a different calendar", "also read my partner's calendar", "always flag emails from Dana", "keep my weekly log in my notes folder": save just that setting with `settings.py --save '{...}'` (it keeps the rest) and read it back. The settings are `timezone`, `email_account`, `write_calendar`, `read_calendars`, `key_people` and `log_file`. Changes to how the planner behaves ("no blocks before 8am", "no weekends", "call them Focus blocks") go in `~/.solnest/weekly-goals-planner/my-instructions.md`.

## Update

Updates install themselves (Step 5). Their settings, weekly log and `my-instructions.md` are in `~/.solnest/weekly-goals-planner/`, outside the skill folder, so they survive every update. Any file they added to the skill folder is left alone too.

Only when the user asks to update now:

```bash
SKILL="$HOME/.claude/skills/weekly-goals-planner"; "$SKILL/bin/py" "$SKILL/scripts/update.py" && "$SKILL/bin/py" "$SKILL/scripts/settings.py" >/dev/null && echo "[ok] settings check starts"
```

Then run the Step 5 line once more, so a newer auto-updater is picked up. To go back one version: `"$HOME/.claude/skills/weekly-goals-planner/bin/py" "$HOME/.claude/skills/weekly-goals-planner/scripts/update.py" --undo`. If `scripts/update.py` is missing (a copy from before automatic updates), run Step 1 instead, then Step 5.

"Is it updating itself?": `~/.claude/skills/weekly-goals-planner/bin/py ~/.solnest/autoupdate.py status`. Use `pause` in place of `status` to stop all automatic updates, and `resume` to turn them back on.

If `status` shows the last check failed, offer to update now with the line above.

## Repair

Run Step 1 again, then Step 5. Their settings and weekly log are kept.

## Uninstall

```bash
~/.claude/skills/weekly-goals-planner/bin/py ~/.solnest/autoupdate.py remove --name weekly-goals-planner
```

Then, after a plain yes from the user, delete the folder `~/.claude/skills/weekly-goals-planner`. Their settings and weekly log in `~/.solnest/weekly-goals-planner/` stay unless they ask for those to go too. Blocks already on their calendar stay there.
