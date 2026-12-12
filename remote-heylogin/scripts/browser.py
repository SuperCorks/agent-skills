#!/usr/bin/env python3
"""Run a single supervised Chrome session on Simon's rootless Docker host."""
import argparse
import io
from pathlib import Path
import re
import shlex
import socket
import subprocess
import sys
import tarfile

from viewer import serve

HOST = "sim.agents.hoptech.ca"
RECEIPT = "SHA256:fuOuFDWj574xtMzokY8tHYGmwvQHMXk483B2okvn8yI"
IMAGE = "remote-heylogin:local"
NAME = "remote-heylogin"
VOLUME = NAME + "-profile"
LABEL = "ca.corcos.remote-heylogin"
STORE = "https://chromewebstore.google.com/detail/heylogin-%E2%80%93-password-manag/pggafokhnhmepobjlhgaibeblogakipe"
HERE = Path(__file__).resolve().parent


def transport(local):
    if local:
        if socket.gethostname() != "sim" or Path.home() != Path("/home/agent"):
            sys.exit("--on-host is only for the configured sim workspace")
        return []
    known = Path.home() / ".ssh/hop-agent-machines_known_hosts"
    keys = subprocess.check_output(["ssh-keygen", "-F", f"[{HOST}]:22000", "-f", known])
    lines = subprocess.check_output(["ssh-keygen", "-lf", "-"], input=keys).decode().splitlines()
    if not lines or any(line.split()[1] != RECEIPT for line in lines):
        sys.exit("Unexpected SSH receipt. Check $remote-hosts before proceeding.")
    return ["ssh", "-T", "-oBatchMode=yes", "-oConnectTimeout=10", "-oIdentitiesOnly=yes",
            "-oStrictHostKeyChecking=yes", f"-oUserKnownHostsFile={known}",
            "-oGlobalKnownHostsFile=/dev/null", "-oUpdateHostKeys=no", "-oControlPath=none",
            "-oClearAllForwardings=yes", "-p", "22000", "-l", "agent", HOST]


def command(*args):
    return ssh + [shlex.join(args)] if ssh else list(args)


def run(*args, data=b""):
    return subprocess.check_output(command(*args), input=data).decode().strip()


def build():
    # Never send the skill checkout, browser files, or local environment as build context.
    buf = io.BytesIO()
    with tarfile.open(mode="w:gz", format=tarfile.USTAR_FORMAT, fileobj=buf) as archive:
        for src in ("Dockerfile", "launch.sh"):
            archive.add(HERE / src, arcname=src)
    subprocess.run(command("docker", "build", "--no-cache", "-t", IMAGE, "-"),
                   input=buf.getvalue(), check=True)


def current():
    return run("docker", "ps", "--no-trunc", "--filter", f"name=^/{NAME}$",
               "--filter", f"label={LABEL}=1", "--format", "{{.ID}}")


def profile():
    names = run("docker", "volume", "ls", "--format", "{{.Name}}").splitlines()
    if VOLUME not in names:
        return False
    if run("docker", "volume", "inspect", "-f", '{{index .Labels "' + LABEL + '"}}', VOLUME) != "1":
        sys.exit("An unrelated volume has the profile name. Leaving it untouched.")
    return True


def stop(cid):
    if not re.fullmatch("[0-9a-f]{64}", cid) or current() != cid:
        sys.exit("No matching live skill session. Refusing to stop another browser.")
    run("docker", "stop", "-t", "15", cid)
    if current() == cid:
        sys.exit("Browser still running")
    print("Browser stopped. No profile volume removed.")


def start(args):
    if current():
        sys.exit("Remote browser busy. Keep the current owner's session intact.")
    run("docker", "image", "inspect", "--format", "{{.Id}}", IMAGE)
    if args.temporary:
        storage = ["--tmpfs", "/profile:rw,nosuid,nodev,mode=0700,uid=1001,gid=1001,size=768m"]
    else:
        if not profile():
            if not args.enroll:
                sys.exit("No persistent profile. First pairing requires open --enroll.")
            run("docker", "volume", "create", "--label", LABEL + "=1", VOLUME)
        elif args.enroll:
            sys.exit("Profile already exists. Use open, then verify its pairing in the UI.")
        storage = ["--mount", f"type=volume,src={VOLUME},dst=/profile"]
    # Playwright's published container policy permits Chrome's user namespace sandbox.
    # Docker reads this file on the CLI host. Do not fall back to an unconfined browser.
    policy = """set -eu
p=$(mktemp)
trap 'rm -f "$p"' EXIT
curl --max-time 25 -fsSL https://raw.githubusercontent.com/microsoft/playwright/v1.62.1/utils/docker/seccomp_profile.json >"$p"
echo "cc3e61cabda6bbc1e53e54d27ba4d55a9d3be829b6dd1a596f4a7b31b1cc7849  $p" | sha256sum -c - >/dev/null
docker run --security-opt "seccomp=$p" "$@"
"""
    cid = run("bash", "-c", policy, "browser", "--rm", "-d", "--init",
              "--name", NAME, "--hostname", NAME, "--label", LABEL + "=1", "--cap-drop=ALL", "--cap-add=SYS_CHROOT",
              "--security-opt=no-new-privileges", "--shm-size=512m", "--memory=2400m",
              "--pids-limit=520", "--log-driver=none", *storage, IMAGE,
              STORE if args.enroll else "about:blank", str(args.minutes * 60))
    print(f"Session {cid} (maximum {args.minutes} minutes)", flush=True)
    try:
        run("docker", "exec", cid, "bash", "-c", """
for _ in {1..60}; do
    if pgrep -x chrome >/dev/null && test -w /profile &&
        (: >/dev/tcp/127.0.0.1/5930) 2>/dev/null &&
        (: >/dev/tcp/127.0.0.1/6090) 2>/dev/null; then exit 0; fi
    sleep .25
done
exit 1""")
        serve(command, cid, args.minutes * 60)
    finally:
        if current() == cid:
            stop(cid)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--on-host", action="store_true", help="run directly inside sim")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("build")
    sub.add_parser("status")
    sub.add_parser("stop").add_argument("id")
    op = sub.add_parser("open")
    mode = op.add_mutually_exclusive_group()
    mode.add_argument("--temporary", action="store_true", help="isolated scratch profile")
    mode.add_argument("--enroll", action="store_true", help="create the dedicated profile once")
    op.add_argument("--minutes", type=int, default=30, metavar="1-90")
    args = parser.parse_args()
    if args.action == "open" and not 1 <= args.minutes <= 90:
        parser.error("minutes must be between 1 and 90")
    global ssh
    ssh = transport(args.on_host)
    if "name=rootless" not in run("docker", "info", "--format", "{{json .SecurityOptions}}"):
        sys.exit("Expected the rootless Docker sidecar")
    if args.action == "build":
        build()
    elif args.action == "status":
        print("Image:", run("docker", "image", "ls", "-q", IMAGE) or "missing")
        print("Profile:", "exists (check pairing in UI)" if profile() else "absent")
        print("Browser:", current() or "stopped")
    elif args.action == "stop":
        stop(args.id)
    else:
        start(args)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
    except subprocess.CalledProcessError as exc:
        sys.exit(f"Host or Docker operation failed (exit {exc.returncode}). Check status.")
