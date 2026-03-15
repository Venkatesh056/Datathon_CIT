"""
ClaimGuard AI — clean restart helper
Kills anything on ports 8000 and 5173, then starts fresh.
Run: python restart.py
"""
import subprocess, sys, os, signal, time, threading

ROOT     = os.path.dirname(os.path.abspath(__file__))
BACKEND  = os.path.join(ROOT, 'backend')
FRONTEND = os.path.join(ROOT, 'claimguard-frontend')
PYTHON   = os.path.join(ROOT, 'data', 'Scripts', 'python.exe')
if not os.path.exists(PYTHON):
    PYTHON = sys.executable

def kill_port(port):
    try:
        result = subprocess.check_output(
            f'netstat -ano | findstr :{port}', shell=True, stderr=subprocess.DEVNULL
        ).decode()
        for line in result.strip().splitlines():
            parts = line.split()
            if parts and parts[-1].isdigit():
                pid = int(parts[-1])
                subprocess.call(f'taskkill /PID {pid} /F', shell=True,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                print(f'[RESTART] Killed PID {pid} (port {port})')
    except Exception:
        pass

print('[RESTART] Releasing ports 8000 and 5173...')
kill_port(8000)
kill_port(5173)
time.sleep(2)

processes = []

def stream(proc, label, color):
    RESET = '\033[0m'
    for line in iter(proc.stdout.readline, b''):
        text = line.decode(errors='replace').rstrip()
        if text:
            print(f'{color}[{label}]{RESET} {text}', flush=True)

print('[RESTART] Starting backend...')
env = os.environ.copy()
env['PYTHONUNBUFFERED'] = '1'
be = subprocess.Popen(
    [PYTHON, '-m', 'uvicorn', 'main:app', '--host', '0.0.0.0', '--port', '8000', '--reload'],
    cwd=BACKEND, env=env,
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
)
processes.append(be)
threading.Thread(target=stream, args=(be, 'BACKEND', '\033[34m'), daemon=True).start()

time.sleep(3)
print('[RESTART] Starting frontend...')
fe = subprocess.Popen(
    ['npm.cmd', 'run', 'dev'],
    cwd=FRONTEND,
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    shell=True,
)
processes.append(fe)
threading.Thread(target=stream, args=(fe, 'FRONTEND', '\033[35m'), daemon=True).start()

print('\033[32m')
print('  ClaimGuard AI restarted!')
print('  Backend  → http://localhost:8000')
print('  Frontend → http://localhost:5173')
print('\033[0m')

def shutdown(signum=None, frame=None):
    for p in processes:
        try: p.terminate()
        except: pass
    sys.exit(0)

signal.signal(signal.SIGINT, shutdown)
signal.signal(signal.SIGTERM, shutdown)

while True:
    time.sleep(1)
    if be.poll() is not None:
        print('[RESTART] Backend exited. Shutting down.')
        shutdown()
