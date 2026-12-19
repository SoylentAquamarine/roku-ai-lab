# tools

Windows PowerShell scripts for building and installing a Roku app.

| Script | What it does | Status |
|---|---|---|
| `build-channel.ps1 -Channel channels\roku-ai-shell` | Zips an app folder into `build\<name>.zip` with forward-slash paths and the manifest at the root (Windows' own Compress-Archive can write backslashes, which a Roku may refuse) | Tested |
| `sideload.ps1 -Roku ROKU_IP -Zip build\roku-ai-shell.zip` | Uploads the zip to a Roku in developer mode (asks for the `rokudev` password in the window; never stored), then opens it with ECP `launch/dev` | Tested |

On Linux or macOS, zip the folder's contents (`cd channels/roku-ai-shell && zip -r ../../app.zip .`) and upload it
at `http://ROKU_IP` or with `curl --digest -u rokudev -F mysubmit=Install -F archive=@app.zip http://ROKU_IP/plugin_install`.

Planned: `roku.ps1` to find every Roku on the network and send commands, and a desktop app.

Rules: tools take the Roku's address as a parameter or find it on the network. Never hard-code an address, password
or device ID (see AGENTS.md).
