import json
import sys
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import ApplicationHandler, ENGINE


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),ApplicationHandler)
        cls.url=f'http://127.0.0.1:{cls.server.server_address[1]}'
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def get(self,path):
        return urllib.request.urlopen(self.url+path,timeout=5)
    def post(self,data):
        request=urllib.request.Request(self.url+'/api/evaluate',data=data,headers={'Content-Type':'application/json'})
        return urllib.request.urlopen(request,timeout=5)
    def test_metadata_and_health(self):
        with self.get('/api/health') as r:self.assertEqual(json.load(r)['status'],'ok')
        with self.get('/api/metadata') as r:self.assertEqual(len(json.load(r)['information_types']),29)
    def test_static_files(self):
        for path in ['/','/app-codex.js','/styles-codex.css']:
            with self.get(path) as r:self.assertEqual(r.status,200)
    def test_post_office(self):
        with self.post(json.dumps(ENGINE.presets[0]).encode()) as r:
            self.assertEqual(json.load(r)['summary']['applicable'],12)
    def test_invalid_json_and_schema(self):
        for value in [b'{}',b'null',b'[]',b'{',b'\xff']:
            with self.assertRaises(urllib.error.HTTPError) as c:self.post(value)
            self.assertEqual(c.exception.code,400);c.exception.close()
    def test_path_traversal_blocked(self):
        with self.assertRaises(urllib.error.HTTPError) as c:self.get('/%2e%2e/engine.py')
        self.assertEqual(c.exception.code,403);c.exception.close()


if __name__=='__main__':unittest.main()
