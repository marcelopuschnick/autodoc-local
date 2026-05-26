#!/usr/bin/env python3
"""
file_watcher.py
Monitora mudancas em arquivos Python e dispara re-geracao de documentacao.
"""
import time, sys
from pathlib import Path

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
except ImportError:
    print("pip install watchdog")
    sys.exit(1)

from auto_documenter import document_project


class DocHandler(FileSystemEventHandler):
    def __init__(self, project_path, output_dir):
        self.project = Path(project_path)
        self.output = Path(output_dir)
        self.last_run = 0

    def on_modified(self, event):
        if event.is_directory:
            return
        if event.src_path.endswith(".py"):
            # Debounce: aguarda 3s apos ultima mudanca
            now = time.time()
            if now - self.last_run < 3:
                return
            self.last_run = now
            print(f"[WATCH] Mudanca detectada: {event.src_path}")
            time.sleep(1.5)  # aguarda arquivo estabilizar
            print("[WATCH] Re-gerando documentacao...")
            document_project(self.project, self.output)
            print("[WATCH] Pronta. Aguardando proxima mudanca...")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", default=".", help="Pasta do projeto a monitorar")
    parser.add_argument("--output", default="./docs", help="Pasta de documentacao")
    args = parser.parse_args()

    handler = DocHandler(args.path, args.output)
    observer = Observer()
    observer.schedule(handler, args.path, recursive=True)
    observer.start()
    print(f"[WATCH] Monitorando {args.path}/ — Ctrl+C para parar.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
