import socket
import sys
from pathlib import Path
from threading import Thread

import uvicorn


def main():
    server = uvicorn.Server(uvicorn.Config("app.main:app", access_log=False))

    def esperar_cierre():
        sys.stdin.readline()
        server.should_exit = True

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        Path(sys.argv[1]).write_text(str(listener.getsockname()[1]), encoding="utf-8")
        Thread(target=esperar_cierre, daemon=True).start()
        server.run(sockets=[listener])


if __name__ == "__main__":
    main()
