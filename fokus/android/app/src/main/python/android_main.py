# -*- coding: utf-8 -*-
"""Fokus внутри Android-приложения: тот же сервер, что и на Mac, в потоке процесса приложения.

Другие приложения планшета тоже видят 127.0.0.1, поэтому API пускает только окно Fokus —
по случайному ключу в cookie (App.token), который живёт до закрытия процесса.
"""
import os
import secrets
import sys
import threading

import db
import server

_running = None


def start(files_dir, on_shutdown):
    """→ 'порт ключ'. Повторный вызов в том же процессе возвращает уже работающий сервер."""
    global _running
    if _running is None:
        path = os.path.join(files_dir, 'data', 'fokus.db')
        try:
            db.backup(path, os.path.join(files_dir, 'data', 'backups'), keep=10)
        except Exception as e:  # копия не должна мешать запуску
            sys.stderr.write('бэкап не удался: %s\n' % e)
        app = server.make_app(db.connect(path), server.today, db_path=path, static_dir=files_dir)
        app.token = secrets.token_urlsafe(32)
        app.shutdown_hook = on_shutdown.run
        try:
            http = server.make_server(app, port=server.DEFAULT_PORT)  # постоянный порт: к нему привязан размер текста
        except OSError:
            http = server.make_server(app, port=0)
        threading.Thread(target=http.serve_forever, name='fokus-http', daemon=True).start()
        _running = '%d %s' % (app.port, app.token)
    return _running
