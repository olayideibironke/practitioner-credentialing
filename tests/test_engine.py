import hashlib, json, unittest
from pathlib import Path
from credentialing.engine import process, validate
ROOT=Path(__file__).resolve().parents[1]
class EngineTests(unittest.TestCase):
    def test_snapshots_schema_shape_and_chain(self):
        paths=process(); prev=None
        for i,p in enumerate(paths,1):
            s=json.loads(p.read_text()); validate(s); self.assertEqual(s['batch'],i)
            self.assertEqual(s['predecessor'],prev)
            prev={'path':f'snapshots/snapshot-{i:02d}.json','sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    def test_no_invented_identity(self):
        for p in sorted((ROOT/'snapshots').glob('*.json')):
            s=json.loads(p.read_text()); self.assertEqual([a['application_id'] for a in s['applications']],['UNAVAILABLE_SOURCE_EXPORTS'])
if __name__ == '__main__': unittest.main()
