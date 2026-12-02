## نِطاق · Nitaq — desktop app

The Nitaq control center in its own window: no terminal, no Python needed.

| System | Download | How to open |
|---|---|---|
| **Windows 10/11** | `Nitaq-Setup-Windows-x64.exe` (installer) or `Nitaq-Windows-x64.exe` (portable) | Run the installer: Nitaq goes to the Start menu and the desktop, with an uninstaller. |
| **macOS (Apple Silicon)** | `Nitaq-macOS.dmg` or `Nitaq-macOS.zip` | Open the DMG, drag **Nitaq** to Applications and open it. |
| **macOS (Intel)** | `Nitaq-macOS-Intel.dmg` or `Nitaq-macOS-Intel.zip` | The same, for Intel Macs. |
| **Linux (x64)** | `Nitaq-Linux-x64.deb` (Ubuntu/Debian) or `Nitaq-Linux-x64.tar.gz` (any distribution) | `sudo apt install ./Nitaq-Linux-x64.deb`, or unpack the tar.gz and run `Nitaq/install.sh`. |
| **Linux (ARM64)** | `Nitaq-Linux-arm64.deb` or `Nitaq-Linux-arm64.tar.gz` | The same, for ARM64 (Raspberry Pi 4/5 and others). |

First open only: if Windows shows "Windows protected your PC", click **More info → Run anyway**; if macOS says it
cannot check the app, open **System Settings → Privacy & Security → Open Anyway**.

What is inside: your AI agents (Claude Code, Gemini CLI) and their protection, every skill file with Nitaq's
verdict, MCP servers, the Nitaq Gateway with approve/deny buttons, Pi with Nitaq in one click, the policy with a live "try a decision", and the activity log. Arabic and English.

New in 1.3.0: Pi before/after (the app's Pi page puts Nitaq in front of the Pi coding agent in one click), the
Linux window opens on every desktop (including Hyprland and CachyOS), and a stronger guard. Updates are announced
inside the app.

Everything runs on your computer (127.0.0.1 only). The Pi demo can use a free Gemini API key, pasted in the app once; it is stored on your computer only.
