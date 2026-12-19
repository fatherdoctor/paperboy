import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

import yaml
from PIL import Image

from workbench import pull_eink


class PullTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.dest = Path(directory.name) / 'current.png'
        paths = patch.multiple(pull_eink, DEST_DIR=directory.name, DEST=str(self.dest))
        paths.start()
        self.addCleanup(paths.stop)
        for obj, name in ((pull_eink.urllib.request, 'urlopen'), (pull_eink, 'push_if_needed')):
            mock = patch.object(obj, name)
            setattr(self, name, mock.start())
            self.addCleanup(mock.stop)
        self.push_if_needed.return_value = 0

    def fetch(self, headers):
        response = io.BytesIO()
        Image.new('RGB', (1200, 1600)).save(response, 'PNG')
        response.seek(0)
        response.headers = headers
        self.urlopen.return_value = response
        self.assertEqual(pull_eink.main(), 0)
        return self.urlopen.call_args.args[0]

    def test_server_date_survives_local_clock_change_and_304_retries_push(self):
        date = 'Sat, 28 Nov 2026 18:00:00 GMT'
        request = self.fetch({'Last-Modified': date})
        self.assertNotIn('If-modified-since', request.headers)
        os.utime(self.dest, (100, 100))
        self.urlopen.side_effect = HTTPError(pull_eink.SRC, 304, 'Not Modified', {}, None)
        self.assertEqual(pull_eink.main(), 0)
        self.assertEqual(self.urlopen.call_args.args[0].get_header('If-modified-since'), date)
        self.assertEqual(self.push_if_needed.call_count, 2)

    def test_no_server_date_means_unconditional_fetch(self):
        self.fetch({'Last-Modified': 'Sat, 28 Nov 2026 18:00:00 GMT'})
        self.fetch({})
        self.assertNotIn('If-modified-since', self.fetch({'Last-Modified': 'bad date'}).headers)
        self.assertNotIn('If-modified-since', self.fetch({}).headers)


class WatcherTests(unittest.TestCase):
    def test_one_trigger_per_save(self):
        path = Path(__file__).resolve().parents[1] / 'ha/packages/paperboy.yaml'
        package = yaml.safe_load(path.read_text(encoding='utf-8'))
        watcher = next(a for a in package['automation'] if a['id'] == 'paperboy_publish_on_new_image')
        events = [t['event_data']['event_type'] for t in watcher['trigger']
                  if t['event_type'] == 'folder_watcher']
        self.assertCountEqual(events, ['closed', 'moved'])


if __name__ == '__main__':
    unittest.main()
