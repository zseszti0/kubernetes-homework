"""One image, two roles. APP_MODE selects the process at startup."""
import logging
import math
import os
import socket
import time
from concurrent.futures import ThreadPoolExecutor

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)
HOST = socket.gethostname()
VERSION = "2.0"
MESSAGE = "Hello from Python v2!"


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/api/message")
def message():
    return jsonify(message=MESSAGE, application="Kubernetes homework")


@app.get("/api/info")
def info():
    return jsonify(hostname=HOST, version=VERSION)


@app.get("/api/compute")
def compute():
    try:
        seconds = float(request.args.get("seconds", "1"))
        if not math.isfinite(seconds) or seconds <= 0:
            raise ValueError
    except ValueError:
        return jsonify(error="seconds must be a positive finite number"), 400

    start = time.monotonic()
    deadline = start + min(seconds, 15.0)
    count, candidate = 0, 2
    while time.monotonic() < deadline:
        for divisor in range(2, math.isqrt(candidate) + 1):
            if candidate % divisor == 0:
                break
        else:
            count += 1
        candidate += 1
    return jsonify(hostname=HOST, calculation="prime numbers", result=count,
                   execution_time=round(time.monotonic() - start, 3))


def generate():
    url = os.environ["BACKEND_URL"].rstrip("/") + "/api/compute"
    interval = float(os.environ["REQUEST_INTERVAL"])
    duration = float(os.environ["COMPUTE_DURATION"])
    workers = int(os.environ["CONCURRENT_REQUESTS"])
    if not (0 < interval < math.inf and 0 < duration <= 15 and 1 <= workers <= 10):
        raise ValueError("Check interval > 0, duration in (0,15] and workers in [1,10]")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

    def send(_):
        try:
            response = requests.get(url, params={"seconds": duration}, timeout=(3, 35))
            response.raise_for_status()
            logging.info("HTTP %s %s", response.status_code, response.text.strip())
        except requests.RequestException as error:
            logging.warning("Request failed: %s", error)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        while True:
            logging.info("url=%s interval=%g duration=%g concurrent=%s",
                         url, interval, duration, workers)
            list(pool.map(send, range(workers)))
            time.sleep(interval)


if __name__ == "__main__":
    mode = os.environ["APP_MODE"]
    if mode == "server":
        os.execlp("gunicorn", "gunicorn", "--no-control-socket", "--bind", "0.0.0.0:5000",
                  "--workers", "1", "--threads", "14", "--timeout", "60", "app:app")
    elif mode == "load-generator":
        generate()
    else:
        raise SystemExit("APP_MODE must be server or load-generator")
