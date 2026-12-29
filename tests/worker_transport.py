"""Run a staged worker in a fresh interpreter. Only the wire and gws responses are synthetic."""
from collections import deque
from http import client
import io
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys


class Reply(io.BytesIO):
    def getheader(self, name, default=None):
        return self.headers.get(name.lower(), default)

    @property
    def length(self):
        return len(self.getbuffer()) - self.tell()


class Transport:
    def __init__(self, config):
        self.calls = deque(config["requests"])
        self.deny = config["deny"]
        self.failed = False
        self.git_objects = {str(Path(repo) / ".git/objects") for repo in config["repositories"]}
        self.read_objects = set()

    def next(self, host, command):
        if self.calls:
            origin, route, data = self.calls.popleft()
            match = command.startswith(route) if host else re.fullmatch(
                ".*?".join(re.escape(part) for part in route.split("<*>")), command)
            if origin == host and match:
                if isinstance(data, str) and (not host or command == "GET /ping"):
                    return data.encode()
                return json.dumps(data).encode()
        self.failed = True
        raise AssertionError("Unexpected request")

    def cli(self, args, **kwargs):
        executable = Path(args[0]).name
        if not 0 < kwargs.get("timeout", 0) <= 180:
            raise AssertionError("Missing CLI timeout")
        if args[:1] == ["gws"] and args[-4:-1] == ["--format", "json", "--params"]:
            command = " ".join(args[1:-4])
        elif args[:4] == ["/usr/bin/osascript", "-l", "JavaScript", "-"]:
            command = "osascript " + args[-1]
        elif executable in {"bearcli", "tmeet", "lark-cli", "dws", "wecom-cli"}:
            command = " ".join([executable, *args[1:]])
        else:
            self.failed = True
            raise AssertionError("Unexpected CLI invocation")
        value = self.next("", command)
        return subprocess.CompletedProcess(args, 1 if self.deny else 0, b"" if self.deny else value)

    def connect(self, host, port=None, *, timeout):
        if port is not None:
            host = f"{host}:{port}"
        if not 0 < timeout <= 180:
            raise AssertionError("Missing timeout")
        transport = self

        class Connection:
            def request(self, method, url, body=None, headers=None):
                rpc = json.loads(body)["method"] if method == "POST" and url == "/mcp" else None
                route = method + " " + url + (" " + rpc if rpc else "")
                value = transport.next(host, route)
                notification = rpc == "notifications/initialized"
                self.reply = Reply(b'{"error":"denied"}' if transport.deny else b"" if notification else value)
                self.reply.status = 403 if transport.deny else 202 if notification else 200
                self.reply.headers = {"content-type": "application/json"}
                if rpc == "initialize":
                    self.reply.headers["mcp-session-id"] = "sample-session"

            def getresponse(self):
                return self.reply

            def close(self):
                self.reply.close()

        return Connection()


def offline(event, args):
    if event == "subprocess.Popen" and transport.git_objects:
        executable, command, _, environment = args
        objects = (environment or {}).get("GIT_OBJECT_DIRECTORY")
        if (executable == "/usr/bin/git" and objects in transport.git_objects and "log" in command
                and "--git-dir=." in command and environment.get("GIT_ALLOW_PROTOCOL") == ""):
            transport.read_objects.add(objects)
            return
        transport.failed = True
    if event.startswith("socket.") or event in ("subprocess.Popen", "os.system", "os.posix_spawn"):
        raise AssertionError("Unexpected external I/O")


if __name__ == "__main__":
    script, config = sys.argv[1:]
    sys.argv = [script]
    transport = Transport(json.loads(Path(config).read_bytes()))
    client.HTTPConnection = transport.connect
    client.HTTPSConnection = transport.connect
    subprocess.run = transport.cli
    sys.addaudithook(offline)
    try:
        runpy.run_path(script, run_name="__main__")
    finally:
        if (transport.failed or transport.calls or
                (not transport.deny and transport.read_objects != transport.git_objects)):
            sys.exit(77)
