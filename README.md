# CodexMeter Daemon (experimental MVP)

Fork of [clawdmeter-daemon](https://github.com/giovi321/clawdmeter-daemon), using the authenticated local Codex CLI app-server instead of Claude usage. No firmware update is required.

## Windows quick start

Prerequisites: Python 3.11+, Git and Codex CLI logged in via ChatGPT.

```powershell
codex login status
py -3 -m pip install -r requirements.txt
py -3 -c "from codex_usage import get_usage; print(get_usage())"
py -3 clawdmeter_daemon.py --push-to 192.168.137.133 --no-discover --no-tray
```

Choose the native Usage display mode in smalltv-mod, not the custom pull-based theme. The computer sends HTTP POST to /api/usage. The firmware still shows its original Claude mascot. Use actual device IPs; repeat --push-to for multiple devices. Remove --no-tray for tray UI. For discovery use --push instead. The default transport is push. Serve mode is opt-in and binds loopback by default. Do not expose it publicly.

The provider requests account/rateLimits/read and maps exactly the Codex 300-minute and 10080-minute windows into the existing s/sr/w/wr/st/ok contract. Missing windows fail rather than inventing percentages. Failed polls stop fresh pushes; the device may retain its previous reading. No credentials are copied to the device.

## Remaining quota display

Add `--remaining` to display available quota instead of consumed quota:

```powershell
py -3 clawdmeter_daemon.py --push-to 192.168.137.133 --no-discover --no-tray --remaining
```

The choice is saved in the daemon config and reused on subsequent runs, including autostart. Use `--used` to restore the default consumed-quota view. Both transports and the tray use the selected percentages. Reset countdowns and actual limit severity are unchanged; the provider itself still returns consumed quota.

**Firmware caveat:** stock smalltv-mod interprets the numbers as consumed quota. In remaining mode its labels, bar colors, mascot and any weekly pace indicator will be misleading (100% remaining may look red). Use `--used` for accurate native usage semantics. The remaining mode is an opt-in numeric compatibility workaround, not a firmware UI change.

Run conversion tests with `py -3 -m unittest discover -s tests`.

This branch is an MVP, not a finished release. Original Claude-specific helper code and mascot remain in the inherited source, but the polling path uses Codex and Claude hooks are disabled. Original convenience installers are not yet rebranded; use manual commands above. Native firmware branding, installer cleanup, autostart and end-to-end testing remain pending. Config/log names for the new daemon are ~/.codexmeter-daemon.json and ~/.codexmeter-daemon.log.

License: WTFPL, as inherited from upstream.
