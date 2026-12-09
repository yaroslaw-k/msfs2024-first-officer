"""Chat-side client: fo <command>[; <command> ...]  -> sends to the first officer window."""
import sys
import urllib.error
import urllib.request

URL = "http://127.0.0.1:47800/cmd"


def main():
    line = " ".join(sys.argv[1:]).strip() or "state"
    rc = 0
    for cmd in [c.strip() for c in line.split(";") if c.strip()]:
        req = urllib.request.Request(URL, data=cmd.encode("utf-8"), method="POST")
        try:
            out = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
        except urllib.error.URLError:
            print("✗ Окно второго пилота не запущено. Запусти fo-window.cmd")
            return 2
        if len(line.split(";")) > 1:
            print(f"> {cmd}")
        print(out)
        if out.startswith("✗"):
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
