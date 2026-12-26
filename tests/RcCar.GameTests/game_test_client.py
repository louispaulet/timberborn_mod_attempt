"""Send one command to the optional in-game RC test bridge."""
import time


def command(directory, text):
    response = directory / "response.txt"
    response.unlink(missing_ok=True)
    pending = directory / "pending.txt"
    pending.write_text(text)
    pending.replace(directory / "request.txt")
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if response.exists():
            value = response.read_text()
            if value.startswith("ERROR"):
                raise RuntimeError(value)
            return tuple(map(float, value.split()))
        time.sleep(0.02)
    raise TimeoutError("No live game test response to: " + text)
