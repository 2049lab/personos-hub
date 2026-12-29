"""Run a staged worker in a fresh interpreter. Only the wire and gws responses are synthetic."""
from collections import deque
from http import client
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys


class Reply(io.BytesIO):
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
            if origin == host and (route == command if not host else command.startswith(route)):
                return json.dumps(data).encode()
        self.failed = True
        raise AssertionError("Unexpected request")

    def cli(self, args, **kwargs):
        if args[:1] != ["gws"] or args[-4:-1] != ["--format", "json", "--params"] or not kwargs.get("timeout"):
            self.failed = True
            raise AssertionError("Unexpected CLI invocation")
        value = self.next("", " ".join(args[1:-4]))
        return subprocess.CompletedProcess(args, 1 if self.deny else 0, b"" if self.deny else value)

    def connect(self, host, *, timeout):
        if not 0 < timeout <= 180:
            raise AssertionError("Missing timeout")
        transport = self

        class Connection:
            def request(self, method, url, body=None, headers=None):
                value = transport.next(host, method + " " + url)
                self.reply = Reply(b'{"error":"denied"}' if transport.deny else value)
                self.reply.status = 403 if transport.deny else 200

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
    client.HTTPSConnection = transport.connect
    subprocess.run = transport.cli
    sys.addaudithook(offline)
    try:
        runpy.run_path(script, run_name="__main__")
    finally:
        if (transport.failed or transport.calls or
                (not transport.deny and transport.read_objects != transport.git_objects)):
            sys.exit(77)
