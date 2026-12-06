from pathlib import Path
import socket
import subprocess
import sys

root = Path(__file__).resolve().parent


def libre(port: int) -> bool:
    with socket.socket() as s:
        try:
            s.bind(('127.0.0.1', port))
            return True
        except OSError:
            return False


port = next(p for p in (8501, 8517, 8530, 8765) if libre(p))
print(f'Abre http://localhost:{port}', flush=True)
raise SystemExit(subprocess.call([sys.executable, '-m', 'streamlit', 'run', str(root / 'app.py'),
                                  '--server.address', '127.0.0.1', '--server.port', str(port),
                                  '--browser.gatherUsageStats', 'false', *sys.argv[1:]], cwd=str(root)))  # cwd: carga .streamlit/config.toml
