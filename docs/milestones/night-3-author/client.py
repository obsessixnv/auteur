"""Small JSON-lines MCP client. Run from games/skywire with eng on PATH."""
import json
import subprocess
import sys


class Session:
    def __init__(self, recording=None):
        cmd = ["eng", "mcp", "game.world", "--rules", "rules"]
        if recording:
            cmd.extend(["--inputs", recording])
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  text=True, bufsize=1)
        self.n = 0

    def send(self, message):
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
        self.p.stdin.flush()

    def request(self, method, params):
        self.n += 1
        self.send({"method": method, "params": params, "id": self.n})
        while True:
            raw = self.p.stdout.readline()
            if not raw:
                raise RuntimeError("No reply to " + method + ", launcher exited")
            result = json.loads(raw)
            if result.get("id") != self.n:
                continue
            if "error" in result:
                raise RuntimeError(str(result["error"]))
            return result["result"]

    def __enter__(self):
        self.info = self.request("initialize", {"protocolVersion": "2024-11-05",
                            "clientInfo": {"name": "skywire", "version": "1"},
                            "capabilities": {}})
        self.send({"method": "notifications/initialized"})
        return self

    def __exit__(self, *exc):
        self.p.stdin.close()
        self.p.stdout.close()
        code = self.p.wait()
        if code and not exc[0]:
            raise RuntimeError("Launcher exit " + str(code))

    def tool(self, name, **args):
        return self.request("tools/call", {"name": name, "arguments": args})


if __name__ == "__main__":
    with Session(None if sys.argv[1] == "-" else sys.argv[1]) as game:
        for item in sys.argv[2:]:
            name, _, spec = item.partition("=")
            if name == "tools":
                print(game.info)
                print(json.dumps(game.request("tools/list", {}), indent=2))
                continue
            result = game.tool(name, **json.loads(spec or "{}"))
            for block in result["content"]:
                if block["type"] == "text":
                    print(block["text"])
                elif block["type"] == "image":
                    print("image", block["mimeType"], len(block["data"]))
                else:
                    print(block["type"])
            if result.get("isError"):
                raise RuntimeError(name + " failed")
