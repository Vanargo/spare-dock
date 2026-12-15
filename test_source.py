import tempfile
import unittest
from source import HEADER, ingest, validate, sha, sqlite3, Path


class SourceTest(unittest.TestCase):
    def test_source(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'test.csv'
            row = 'x,2025-01-02 09:00:00,1,1,41,true,true,true,"Dock, A",,,53.4,-6.2,,40'
            def load(rows):
                p.write_text(','.join(HEADER) + '\n' + rows, encoding='utf-8')
                with sqlite3.connect(':memory:') as db:
                    db.execute('create table obs(t,i,n,d,c,lat,lon,status,bad)')
                    return ingest(p, 1, db)
            self.assertEqual(load(row)['suspect'], [1])
            r = dict(bytes=p.stat().st_size, sha256=sha(p))
            validate(p, r)
            p.write_bytes(p.read_bytes()[:-1] + b'9')
            with self.assertRaises(ValueError):
                validate(p, r)
            for x in (row + '\n' + row, row.replace('true', 'bad'), row.replace('-01-', '-02-')):
                with self.assertRaises(ValueError):
                    load(x)
