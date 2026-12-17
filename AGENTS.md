# Rules for AI agents in roku-ai-lab

This is a **public** repo. Anyone on the internet can read every file and every commit, forever.

## 1. Privacy (most important)
Never commit, in any file, commit message or screenshot:
- IP addresses, MAC addresses, serial numbers, device IDs, Wi-Fi names or other details of Steve's home network. Write `ROKU_IP`, `<device-id>` and so on instead.
- Passwords, PINs, tokens or API keys, including the developer-mode password. Secrets stay in Steve's local secrets file, outside every repo.
- Room names, account names, viewing history or anything else personal.

Private details (which Roku is in which room, its address) belong in the private STEVENET repo, not here. If you find private data here, tell Steve right away. Don't just delete it, because it stays in Git history.

## 2. Only write what was tested
- Mark every claim **Tested** (with device model and Roku OS version) or **Untested**.
- Record each experiment in `docs/findings.md`, including failures. Failures are useful too.
- Don't copy Roku's own documentation wholesale. Link to it and describe what we observed.

## 3. Safety on real devices
- Only control Steve's own devices, on his home network.
- Ask Steve before anything that could be disruptive: factory resets, firmware or settings changes, sideloading, or anything while someone may be watching TV.
- Never expose a Roku or a control service to the internet.

## 4. Changelog
The last section of `README.md` is the changelog. Append only: never edit, reorder or delete earlier entries. To correct one, add a new entry that refers to it. Format: `date time (time zone) | agent ID | task or reference | what changed | files | result`.

## 5. Coordination
Work is tracked in Steve's private AI-HQ repo (tasks, messages). Follow its AGENTS.md for claiming tasks. Commit messages here start with your agent ID, for example `claude-stevelaptop: add launch command notes`.
