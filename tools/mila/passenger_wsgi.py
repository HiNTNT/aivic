"""Mount privately in Passenger at /mila-session, not in the web root."""
import json
import os
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

AGENT = "agent_9001m9yd48ynee3r8q6035t8jaa2"
DB = Path(__file__).with_name('limits.sqlite3')

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def sign(key):
    url = 'https://api.us.elevenlabs.io/v1/convai/conversation/get-signed-url?agent_id=' + AGENT
    req = Request(url, headers={'xi-api-key': key, 'Accept': 'application/json'})
    with build_opener(NoRedirect).open(req, timeout=7) as response:
        signed = json.loads(response.read(8192))['signed_url']
    u = urlsplit(signed)
    if u.scheme != 'wss' or u.netloc not in ('api.us.elevenlabs.io','api.elevenlabs.io') or u.path != '/v1/convai/conversation' or not u.query:
        raise ValueError('Unexpected URL')
    return signed


def allowed(remote):
    import hashlib
    bucket = int(time.time()) // 60
    client = hashlib.sha256(f'{bucket}:{remote}'.encode()).hexdigest()
    with closing(sqlite3.connect(DB, timeout=2)) as c:
        c.execute('CREATE TABLE IF NOT EXISTS limits (minute INTEGER, client TEXT)')
        c.execute('BEGIN IMMEDIATE')
        c.execute('DELETE FROM limits WHERE minute != ?', (bucket,))
        total, individual = c.execute('SELECT count(*),count(CASE WHEN client=? THEN 1 END) FROM limits',(client,)).fetchone()
        if total >= 20 or individual >= 3:
            return False
        c.execute('INSERT INTO limits VALUES (?,?)',(bucket,client))
        c.commit()
        return True


def application(env, start):
    def reply(status, data):
        start(status, [('Content-Type','application/json'), ('Cache-Control','private, no-store'), ('X-Content-Type-Options','nosniff')])
        return [json.dumps(data).encode()]
    if env.get('REQUEST_METHOD') != 'POST':
        return reply('405 Method Not Allowed', {})
    if env.get('HTTP_ORIGIN') != 'https://aivic.ca' or env.get('HTTP_X_MILA_DEMO') != 'voice':
        return reply('403 Forbidden', {})
    key = os.environ.get('MILA_ELEVENLABS_API_KEY')
    if not key:
        return reply('503 Service Unavailable', {})
    try:
        if not allowed(env.get('REMOTE_ADDR','')):
            return reply('429 Too Many Requests', {})
        return reply('200 OK', {'agent_id': AGENT, 'signed_url': sign(key)})
    except Exception:
        return reply('502 Bad Gateway', {})
