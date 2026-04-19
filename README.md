# sudo-mcp

MCP server for running `sudo` commands from Claude Code (or any MCP client) using a native desktop password dialog.

The password is collected via **kdialog** (KDE) or **zenity** (GNOME) and **never passes through Claude's context** — it goes directly from the OS dialog to `sudo -S` via stdin.

## Install

```bash
uv sync
```

## Add to Claude Code

Add to `~/.claude.json`:

```json
{
  "mcpServers": {
    "sudo": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "--directory", "/path/to/sudo-mcp", "sudo-mcp"]
    }
  }
}
```

## Tools

### `sudo_exec`

Run a shell command with sudo. A native password dialog pops up on your desktop.

```
sudo_exec(command="swapon /swapfile", timeout=30)
```

### `sudo_test`

Quick test — runs `sudo whoami`, should return `root`.

## Requirements

- Python 3.10+
- KDE Plasma (kdialog) or GNOME (zenity) for the password dialog
- `sudo` configured for the current user

## Security

- Password is collected via native OS dialog, never through Claude/LLM context
- Password is zeroed in memory after use
- sudo's own `[sudo] password for` prompt is filtered from output
- No password caching — each invocation prompts fresh
