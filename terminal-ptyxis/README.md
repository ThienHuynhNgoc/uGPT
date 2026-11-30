# Ubuntu 26.04 Ptyxis Fork Integration (`terminal-ptyxis/`)

Ubuntu 26.04 LTS uses **[Ptyxis](https://gitlab.gnome.org/chergert/ptyxis)** (GTK4 + Libadwaita + GPU-accelerated `VTE` + out-of-process `ptyxis-agent`) as the default terminal emulator (`org.gnome.Ptyxis.desktop`).

## Thin-Fork Architecture

Rather than embedding LLM weights inside the GTK4 GUI process, `uGPT` forks Ptyxis as a **thin UI/IPC client** talking over `$XDG_RUNTIME_DIR/ugptd.sock` to the single resident Rust daemon `ugptd`:

1. **Per-Tab Session Binding (`ptyxis-agent` extension):** When a tab spawns a shell inside its systemd cgroup scope, `ugpt-ptyxis-agent` registers the tab via `DaemonRequest::SpawnSession` and exports `UGPT_SESSION_ID` + `UGPT_SOCKET` into the child shell environment.
2. **Inline Guide & Learning Overlay (VTE OSC Hook):** Shell hooks (`ugpt-sh --init bash|zsh`) emit structured OSC notifications on `exit != 0`, letting `ugpt-terminal` render a compact non-blocking GTK4 banner (`Why / Fix [Tab] / Learn`) without mutating raw PTY scrollback.
3. **Always-On OS Watchdog Pill:** Header bar subscribes to `DaemonRequest::WatchdogStatus` (0-LLM `/proc`, PSI, disk, `systemd` failed units) and pulses an amber pill only when an anomaly triggers.
4. **Native Clipboard Image Paste (`Ctrl+Shift+V`):** When Wayland/X11 clipboard contains PNG/JPEG bytes, `ugpt-terminal` writes `/tmp/ugpt/clip_<ts>.png` and inserts the quoted image path directly into the VTE input stream — routed automatically to `MULTIMODAL_IMAGE` by `ugptd`.
5. **Live Agent Session Tree Drawer & Tier-2/3 Approval Cards:** Sidebar queries `DaemonRequest::ListSessions` to display parent -> child frontier agent trees (e.g., Claude Code spawning 4 child sessions) and renders interactive `[Approve / Deny]` cards for Tier-2/3 system mutations.

## Registering as Default Ubuntu 26.04 Terminal (`xdg-terminal-exec`)

```bash
mkdir -p ~/.config
printf 'org.ugpt.Terminal.desktop\n' > ~/.config/ubuntu-xdg-terminals.list
```

