"""MCP server for running sudo commands via native desktop password dialog."""

import asyncio
import shutil
import subprocess

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("sudo-mcp")

# Password dialog commands in preference order
_DIALOG_COMMANDS = [
    ["kdialog", "--password", "sudo password (sudo-mcp)"],
    ["zenity", "--password", "--title=sudo-mcp"],
]


def _find_dialog() -> list[str]:
    """Find the first available password dialog command."""
    for cmd in _DIALOG_COMMANDS:
        if shutil.which(cmd[0]):
            return cmd
    raise RuntimeError(
        "No password dialog available. Install kdialog (KDE) or zenity (GNOME)."
    )


def _get_password() -> bytes:
    """Prompt for password via native desktop dialog. Password never touches Claude."""
    dialog_cmd = _find_dialog()
    env = dict(__import__("os").environ)
    # Ensure dialog can reach the display
    env.setdefault("DISPLAY", ":0")
    result = subprocess.run(
        dialog_cmd,
        capture_output=True,
        timeout=60,
        env=env,
    )
    if result.returncode != 0:
        raise RuntimeError("Password dialog was cancelled.")
    return result.stdout.strip()


def _run_sudo(command: list[str], password: bytes, timeout: int) -> subprocess.CompletedProcess:
    """Run a command with sudo, piping password via stdin."""
    return subprocess.run(
        ["sudo", "-S", "--"] + command,
        input=password + b"\n",
        capture_output=True,
        timeout=timeout,
    )


@mcp.tool()
def sudo_exec(command: str, timeout: int = 30) -> str:
    """Run a shell command with sudo privileges.

    The password is collected via a native desktop dialog (kdialog/zenity)
    and never passes through Claude's context.

    Args:
        command: The command to run with sudo (e.g. "swapon /swapfile")
        timeout: Max seconds to wait for the command (default 30)
    """
    password = _get_password()
    try:
        result = _run_sudo(
            ["bash", "-c", command],
            password,
            timeout=timeout,
        )
    finally:
        # Zero out password in memory
        password = b"\x00" * len(password)

    stdout = result.stdout.decode(errors="replace").strip()
    stderr = result.stderr.decode(errors="replace").strip()
    # Filter out the sudo password prompt from stderr
    stderr_lines = [
        line for line in stderr.splitlines()
        if not line.startswith("[sudo]") and "password for" not in line.lower()
    ]
    stderr = "\n".join(stderr_lines).strip()

    if result.returncode != 0:
        parts = [f"Exit code: {result.returncode}"]
        if stdout:
            parts.append(f"stdout:\n{stdout}")
        if stderr:
            parts.append(f"stderr:\n{stderr}")
        return "\n".join(parts)

    return stdout if stdout else "(success, no output)"


@mcp.tool()
def sudo_test() -> str:
    """Test that the sudo-mcp password dialog works.

    Runs 'sudo whoami' — should return 'root'.
    """
    return sudo_exec("whoami")


def main():
    mcp.run()


if __name__ == "__main__":
    main()
