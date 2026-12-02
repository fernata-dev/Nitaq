## نِطاق · Nitaq — desktop app

The Nitaq control center in its own window: no terminal, no Python needed.

| System | Download | How to open |
|---|---|---|
| **Windows 10/11** | `Nitaq-Setup-Windows-x64.exe` (installer) or `Nitaq-Windows-x64.exe` (portable) | Run the installer: Nitaq goes to the Start menu and the desktop, with an uninstaller. If SmartScreen says "Windows protected your PC", click **More info → Run anyway** (not code-signed yet). |
| **macOS (Apple Silicon)** | `Nitaq-macOS.dmg` or `Nitaq-macOS.zip` | Open the DMG, drag **Nitaq** to Applications, then **right-click → Open** the first time (not notarized yet). |
| **Linux (x64)** | `Nitaq-Linux-x64.deb` (Ubuntu/Debian) or `Nitaq-Linux-x64.tar.gz` | `sudo apt install ./Nitaq-Linux-x64.deb`, or unpack the tar.gz and run `Nitaq/install.sh`. Opens in Chrome/Chromium/Edge/Brave as an app window, or your default browser. |

What is inside: your AI agents (Claude Code, Gemini CLI) and their protection, every skill file with Nitaq's
verdict, MCP servers, the Nitaq Gateway with approve/deny buttons, Pi with Nitaq in one click, the policy with a live "try a decision", and the activity log. Arabic and English.

New in 1.3.0: Pi before/after (the app's Pi page puts Nitaq in front of the Pi coding agent in one click), the
Linux window opens on every desktop (including Hyprland and CachyOS), and a stronger guard. Updates are announced
inside the app.

Everything runs on your computer (127.0.0.1 only). The Pi demo can use a free Gemini API key, pasted in the app once; it is stored on your computer only.
