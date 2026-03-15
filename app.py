"""
ClaimGuard AI — unified launcher
Run: python app.py
Starts FastAPI backend (port 8000) + Vite frontend (port 5173)
"""

import subprocess, sys, os, signal, time, threading

# Ensure UTF-8 output on Windows terminals
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ROOT    = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.join(ROOT, 'backend')
FRONTEND = os.path.join(ROOT, 'claimguard-frontend')

# Resolve the python / npm executables inside the 'data' venv
if sys.platform == 'win32':
    PYTHON = os.path.join(ROOT, 'data', 'Scripts', 'python.exe')
    NPM    = 'npm.cmd'
else:
    PYTHON = os.path.join(ROOT, 'data', 'bin', 'python')
    NPM    = 'npm'

if not os.path.exists(PYTHON):
    PYTHON = sys.executable          # fallback to current interpreter

processes = []

def stream(proc, label, color):
    """Forward a process's stdout+stderr to the terminal with a label prefix."""
    RESET  = '\033[0m'
    for line in iter(proc.stdout.readline, b''):
        text = line.decode(errors='replace').rstrip()
        if text:
            print(f'{color}[{label}]{RESET} {text}', flush=True)

def start_backend():
    print('\033[34m[LAUNCHER]\033[0m Starting FastAPI backend on http://localhost:8000 …')
    env = os.environ.copy()
    env['PYTHONUNBUFFERED'] = '1'
    proc = subprocess.Popen(
        [PYTHON, '-m', 'uvicorn', 'main:app', '--host', '0.0.0.0',
         '--port', '8000', '--reload'],
        cwd=BACKEND,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    processes.append(proc)
    threading.Thread(target=stream, args=(proc, 'BACKEND', '\033[34m'), daemon=True).start()
    return proc

def start_frontend():
    # Give the backend a moment to bind its port first
    time.sleep(2)
    print('\033[35m[LAUNCHER]\033[0m Starting Vite frontend on http://localhost:5173 …')
    proc = subprocess.Popen(
        [NPM, 'run', 'dev'],
        cwd=FRONTEND,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        shell=(sys.platform == 'win32'),
    )
    processes.append(proc)
    threading.Thread(target=stream, args=(proc, 'FRONTEND', '\033[35m'), daemon=True).start()
    return proc

def shutdown(signum=None, frame=None):
    print('\n\033[33m[LAUNCHER]\033[0m Shutting down …')
    for p in processes:
        try:
            if sys.platform == 'win32':
                p.send_signal(signal.CTRL_C_EVENT)
            else:
                p.terminate()
        except Exception:
            pass
    for p in processes:
        try:
            p.wait(timeout=5)
        except Exception:
            p.kill()
    print('\033[33m[LAUNCHER]\033[0m All processes stopped.')
    sys.exit(0)

if __name__ == '__main__':
    signal.signal(signal.SIGINT,  shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    print('\033[1m\033[32m')
    print('  +--------------------------------------+')
    print('  |      ClaimGuard AI  -  starting      |')
    print('  |  Backend   ->  http://localhost:8000 |')
    print('  |  Frontend  ->  http://localhost:5173 |')
    print('  +--------------------------------------+')
    print('\033[0m')

    be = start_backend()
    fe = start_frontend()

    # Keep main thread alive; exit if either child dies unexpectedly
    while True:
        time.sleep(1)
        if be.poll() is not None:
            print('\033[31m[LAUNCHER]\033[0m Backend exited unexpectedly.')
            shutdown()
        if fe.poll() is not None:
            print('\033[31m[LAUNCHER]\033[0m Frontend exited unexpectedly.')
            shutdown()
