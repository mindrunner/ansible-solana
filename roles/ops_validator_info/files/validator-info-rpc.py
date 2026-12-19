#!/usr/bin/python3 -I
# Managed by Ansible, do not edit.
"""RPC helper of validator-info.sh for clusters without getProgramAccounts.

`solana validator-info publish` asks getProgramAccounts for the info account
of the identity before it publishes, and stops when the RPC does not offer the
method (Agave 5.0 removed it). This helper lets the script work around that:

  probe          exit 0 when the RPC serves getProgramAccounts, 3 when it
                 answers "Method not found", 1 on any other failure
  owner PUBKEY   print the owner program of an account, nothing when the
                 account does not exist
  shim PORTFILE  serve a JSON-RPC proxy on 127.0.0.1 that answers
                 getProgramAccounts with an empty list and passes every other
                 request to the RPC; the chosen port is written to PORTFILE

The RPC URL is read from the file given with --url-file, so it never shows on
a command line. Transient failures (connect errors, timeouts, HTTP 429 and
5xx) are retried with backoff.
"""

import argparse
import http.server
import json
import os
import sys
import time
import urllib.error
import urllib.request

METHOD_NOT_FOUND = -32601
CONFIG_PROGRAM = "Config1111111111111111111111111111111111111"
RETRY_DELAYS = (1, 2, 4, 8)
TIMEOUT = 30


class RpcError(Exception):
    pass


def post(url, body):
    """POST body to url. Returns (status, response bytes) after retries."""
    last = None
    for delay in (0,) + RETRY_DELAYS:
        if delay:
            time.sleep(delay)
        request = urllib.request.Request(
            url, data=body, headers={"Content-Type": "application/json"}, method="POST"
        )
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as err:
            if err.code == 429 or err.code >= 500:
                last = f"HTTP {err.code}"
                continue
            return err.code, err.read()
        except (urllib.error.URLError, TimeoutError, ConnectionError) as err:
            # The message of a URLError can carry the host; never the path,
            # which may hold an API key, because urllib does not put it there.
            last = type(err).__name__
            continue
    raise RpcError(f"RPC unreachable after {len(RETRY_DELAYS) + 1} tries ({last})")


def call(url, method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    status, raw = post(url, body)
    try:
        reply = json.loads(raw)
    except ValueError as err:
        raise RpcError(f"{method}: HTTP {status}, no JSON in the answer") from err
    if not isinstance(reply, dict):
        raise RpcError(f"{method}: HTTP {status}, unexpected answer")
    return reply


def probe(url):
    # dataSize 0 matches no Config account, so a node that has the method
    # answers with an empty list instead of every validator info.
    reply = call(url, "getProgramAccounts", [CONFIG_PROGRAM, {"encoding": "base64", "filters": [{"dataSize": 0}]}])
    error = reply.get("error")
    if error is None and isinstance(reply.get("result"), list):
        return 0
    if isinstance(error, dict) and error.get("code") == METHOD_NOT_FOUND:
        return 3
    print(f"getProgramAccounts probe failed: {error!r}", file=sys.stderr)
    return 1


def owner(url, pubkey):
    reply = call(url, "getAccountInfo", [pubkey, {"encoding": "base64", "commitment": "confirmed"}])
    if "error" in reply:
        print(f"getAccountInfo failed: {reply['error']!r}", file=sys.stderr)
        return 1
    value = (reply.get("result") or {}).get("value")
    if value is not None:
        print(value["owner"])
    return 0


def make_handler(url):
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            try:
                request = json.loads(body)
            except ValueError:
                request = None
            if isinstance(request, dict) and request.get("method") == "getProgramAccounts":
                status = 200
                raw = json.dumps({"jsonrpc": "2.0", "id": request.get("id"), "result": []}).encode()
            else:
                try:
                    status, raw = post(url, body)
                except RpcError as err:
                    status = 502
                    raw = json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32000, "message": str(err)}}).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, format, *args):
            pass

    return Handler


def shim(url, portfile):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), make_handler(url))
    tmp = f"{portfile}.tmp"
    with open(tmp, "w") as f:
        f.write(f"{server.server_address[1]}\n")
    os.replace(tmp, portfile)
    server.serve_forever()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url-file", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("probe")
    p = sub.add_parser("owner")
    p.add_argument("pubkey")
    p = sub.add_parser("shim")
    p.add_argument("portfile")
    args = parser.parse_args(argv)

    with open(args.url_file) as f:
        url = f.read().strip()
    try:
        if args.command == "probe":
            return probe(url)
        if args.command == "owner":
            return owner(url, args.pubkey)
        return shim(url, args.portfile)
    except RpcError as err:
        print(err, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
