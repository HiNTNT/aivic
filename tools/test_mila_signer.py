import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from mila import passenger_wsgi as signer


class MilaSigner(unittest.TestCase):
    def test_fixed_agent_and_access(self):
        env = dict(REQUEST_METHOD='POST', HTTP_ORIGIN='https://aivic.ca', HTTP_X_MILA_DEMO='voice')
        def request(**changes):
            headers = []
            body = signer.application(dict(env, **changes), lambda *args: headers.extend(args))
            self.assertIn(('Cache-Control', 'private, no-store'), headers[1])
            self.assertNotIn(b'test-key', body[0])
            return int(headers[0][:3])
        with tempfile.TemporaryDirectory() as tmp, patch.object(signer, 'DB', Path(tmp)/'test.db'), patch.dict(os.environ, {}, clear=True), patch.object(signer,'build_opener') as op:
            self.assertEqual(request(),503)
            os.environ['MILA_ELEVENLABS_API_KEY']='test-key'
            self.assertEqual(request(REQUEST_METHOD='GET'),405)
            self.assertEqual(request(HTTP_ORIGIN='https://other.invalid'),403)
            self.assertEqual(request(HTTP_X_MILA_DEMO=''),403)
            op.assert_not_called()
            read = op.return_value.open.return_value.__enter__.return_value.read
            read.return_value=b'"invalid"'
            self.assertEqual(request(),502)
            read.return_value=b'{"signed_url":"wss://api.us.elevenlabs.io/v1/convai/conversation?conversation_signature=test"}'
            self.assertEqual(request(QUERY_STRING='agent_id=other'),200)
            req=op.return_value.open.call_args.args[0]
            self.assertEqual(req.full_url,'https://api.us.elevenlabs.io/v1/convai/conversation/get-signed-url?agent_id=agent_9001m9yd48ynee3r8q6035t8jaa2')
            self.assertEqual(req.get_header('Xi-api-key'),'test-key')
            self.assertEqual(request(),200)
            self.assertEqual(request(),429)
