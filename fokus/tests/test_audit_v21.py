# -*- coding: utf-8 -*-
"""Регрессии по аудиту v2.1: App без сокетов, БД во временной папке."""
import json
import os
import shutil
import socket
import sys
import tempfile
import unittest
import urllib.error
from datetime import date, timedelta
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import calendar_ics  # noqa: E402
import db  # noqa: E402
import server  # noqa: E402

NOW = {'importance': 5, 'due': 'today', 'consequence': 'serious', 'who': 'me', 'duration': '30m'}
MID = {'importance': 3, 'due': 'week', 'consequence': 'unpleasant', 'who': 'me', 'duration': '30m'}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='fokus-v21-')
        self.path = os.path.join(self.tmp, 'f.db')
        self.conn = db.connect(self.path)
        self.day = date(2026, 12, 23)
        self.app = server.make_app(self.conn, lambda: self.day, db_path=self.path, port=4321)

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def call(self, method, path, body=None):
        raw = json.dumps(body).encode('utf-8') if body is not None else b''
        status, _, out = self.app.handle(method, path, {'Host': '127.0.0.1:4321'}, raw)
        return status, json.loads(out.decode('utf-8'))

    def add(self, title, answers=NOW, today=False):
        tid = self.call('POST', '/api/tasks', {'title': title, 'answers': answers})[1]['task']['id']
        if today:
            self.assertEqual(self.call('POST', '/api/today', {'task_id': tid})[0], 200)
        return tid


class TestRestore(Base):
    def test_done_task_stays_done(self):
        tid = self.add('a')
        self.call('POST', '/api/tasks/%d/done' % tid)
        self.call('DELETE', '/api/tasks/%d' % tid)
        task = self.call('POST', '/api/tasks/%d/restore' % tid)[1]['task']
        self.assertEqual(task['status'], 'done')
        self.assertTrue(task['done_at'])

    def test_returns_to_today_only_if_slot_free(self):
        a = self.add('a', today=True)
        self.call('DELETE', '/api/tasks/%d' % a)
        self.assertEqual(self.call('POST', '/api/tasks/%d/restore' % a)[1]['task']['is_today'], 1)
        self.call('DELETE', '/api/tasks/%d' % a)
        for i in range(3):
            self.add('b%d' % i, today=True)
        self.assertEqual(self.call('POST', '/api/tasks/%d/restore' % a)[1]['task']['is_today'], 0)
        self.assertEqual(len(self.call('GET', '/api/today')[1]['tasks']), 3)

    def test_not_to_today_on_another_day(self):
        a = self.add('a', today=True)
        self.call('DELETE', '/api/tasks/%d' % a)
        self.day += timedelta(days=1)
        self.assertEqual(self.call('POST', '/api/tasks/%d/restore' % a)[1]['task']['is_today'], 0)


class TestOrder(Base):
    def test_order_is_kept_and_validated(self):
        ids = [self.add('t%d' % i, today=True) for i in range(3)]
        want = [ids[2], ids[0], ids[1]]
        self.assertEqual(self.call('PUT', '/api/today/order', {'ids': want})[0], 200)
        self.assertEqual([t['id'] for t in self.call('GET', '/api/today')[1]['tasks']], want)
        for bad in (None, 'x', ids[:2], ids + [ids[0]], [ids[0]] * 3, ids[:2] + [999], [True, 2, 3]):
            self.assertEqual(self.call('PUT', '/api/today/order', {'ids': bad})[0], 400, bad)
        self.call('POST', '/api/tasks/%d/done' % ids[2])   # сделанные — после открытых
        self.assertEqual([t['id'] for t in self.call('GET', '/api/today')[1]['tasks']], [ids[0], ids[1], ids[2]])
        self.assertNotIn('today_order', self.call('GET', '/api/settings')[1])


class TestRescore(Base):
    def test_threshold_change_applies_at_once_but_keeps_day(self):
        a, b = self.add('в дне', today=True), self.add('вне дня')
        self.call('PUT', '/api/settings', {'thresholds': {'now': 99, 'priority': 45, 'queue': 25}})
        self.assertEqual(self.call('GET', '/api/tasks/%d' % a)[1]['task']['group'], 'now')
        self.assertEqual(self.call('GET', '/api/tasks/%d' % b)[1]['task']['group'], 'priority')

    def test_reopened_after_a_week_has_current_score(self):
        a = self.add('a', MID)
        before = self.call('POST', '/api/tasks/%d/done' % a)[1]['task']['score']
        self.day += timedelta(days=7)
        task = self.call('POST', '/api/tasks/%d/reopen' % a)[1]['task']
        self.assertGreater(task['score'], before)

    def test_patch_is_atomic(self):
        a = self.add('старое')
        self.assertEqual(self.call('PATCH', '/api/tasks/%d' % a, {'title': 'новое', 'project': 'nope'})[0], 400)
        self.assertEqual(self.call('GET', '/api/tasks/%d' % a)[1]['task']['title'], 'старое')


class TestBackup(Base):
    def test_daily_backup_while_running(self):
        self.call('GET', '/api/health')
        folder = os.path.join(self.tmp, 'backups')
        self.assertFalse(os.path.isdir(folder))        # в день запуска копию делает main()
        self.app._backup_day = date.today() - timedelta(days=1)
        self.day += timedelta(days=1)
        self.call('GET', '/api/health')
        self.call('GET', '/api/health')
        self.assertEqual(len(os.listdir(folder)), 1)

    def test_broken_db_leaves_no_half_copy(self):
        bad = os.path.join(self.tmp, 'bad.db')
        with open(bad, 'wb') as f:
            f.write(b'not a database' * 1000)
        folder = os.path.join(self.tmp, 'b2')
        with self.assertRaises(Exception):
            db.backup(bad, folder)
        self.assertEqual(os.listdir(folder), [])


class TestCalendar(Base):
    def test_other_date_does_not_move_cache_window(self):
        self.call('PUT', '/api/settings', {'calendar_urls': ['https://example.com/a.ics']})
        with mock.patch.object(self.app, '_start_calendar_refresh') as start:
            self.call('GET', '/api/calendar?from=2027-06-01&to=2027-06-05')
        self.assertEqual(start.call_args[0][2], self.day)

    def test_private_address_is_refused(self):
        def fake(addr):
            return lambda *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, '', (addr, 443))]
        for addr in ('127.0.0.1', '192.168.1.10', '10.0.0.5', '169.254.169.254'):
            with mock.patch('socket.getaddrinfo', fake(addr)):
                with self.assertRaises(urllib.error.URLError):
                    calendar_ics.fetch_ics('https://intern.example/a.ics')
        for addr in ('142.250.1.1', '198.18.0.7'):     # Google и «fake IP» VPN
            with mock.patch('socket.getaddrinfo', fake(addr)):
                calendar_ics._check_public_host('https://calendar.google.com/a.ics')


class TestToken(Base):
    def test_only_own_window_gets_in(self):
        self.app.token = 'geheim'
        def get(cookie):
            headers = {'Host': '127.0.0.1:4321'}
            if cookie is not None:
                headers['Cookie'] = cookie
            return self.app.handle('GET', '/api/settings', headers, b'')[0]
        self.assertEqual([get(None), get(''), get('fokus_token=x'), get('fokus_token=')], [403] * 4)
        self.assertEqual([get('fokus_token=geheim'), get('a=b; fokus_token=geheim')], [200] * 2)


class TestPage(Base):
    def test_page_cannot_be_framed(self):
        _, headers, _ = self.app.handle('GET', '/', {}, b'')
        self.assertIn(('X-Frame-Options', 'DENY'), headers)


if __name__ == '__main__':
    unittest.main()
