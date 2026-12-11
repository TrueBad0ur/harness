"""Execute one workspace script without a shell; shared by the tool and the runner service."""
import os
import selectors
import shlex
import signal
import subprocess
import time

SCRIPT_TIMEOUT = min(max(float(os.environ.get('SCRIPT_TIMEOUT', '20')), 0.1), 300)
OUTPUT_LIMIT = 12000
ENV = {'PATH': '/usr/local/bin:/usr/bin:/bin', 'LANG': 'C.UTF-8'}


def execute_script(path, cwd, arguments, timeout=SCRIPT_TIMEOUT):
    """Run a script file and return exit code, bounded output and timeout state."""
    arguments = shlex.split(arguments)
    if len(arguments) > 32:
        raise ValueError('At most 32 arguments are allowed')
    command = ['/bin/bash', str(path), *arguments] if path.suffix == '.sh' else [str(path), *arguments]
    if path.suffix != '.sh' and not os.access(path, os.X_OK):
        raise ValueError('Non-shell script must be executable; use chmod first')
    process = subprocess.Popen(command, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               start_new_session=True, env=dict(ENV))
    selector = selectors.DefaultSelector()
    selector.register(process.stdout, selectors.EVENT_READ)
    output = bytearray()
    truncated = False
    deadline = time.monotonic() + timeout
    timed_out = False

    def drain(ready):
        nonlocal truncated
        for key, _ in ready:
            chunk = os.read(key.fd, 4096)
            if not chunk:
                selector.unregister(key.fileobj)
                continue
            available = OUTPUT_LIMIT - len(output)
            output.extend(chunk[:max(0, available)])
            truncated = truncated or len(chunk) > available

    while True:
        if process.poll() is not None:
            # Read what is already buffered, then stop: a background child must not keep the worker busy.
            while (ready := selector.select(0)):
                drain(ready)
            break
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            timed_out = True
            break
        drain(selector.select(min(0.1, remaining)))

    # Kill the whole process group on timeout and after a normal exit, so ordinary background children do not leak.
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    try:
        process.wait(timeout=2)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
    selector.close()
    process.stdout.close()
    return {'exit_code': process.returncode, 'output': output.decode('utf-8', errors='replace'),
            'truncated': truncated, 'timed_out': timed_out}
