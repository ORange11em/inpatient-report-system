"""Copy standalone browser scripts exactly, without executing PHP or JS."""
import hashlib, json, re, sys
from pathlib import Path
root = Path(__file__).resolve().parents[3]
target = Path(sys.argv[1])
target.mkdir(parents=True,exist_ok=False)
records = []
def extract(source, filename, data, offset):
    assert b'<?' not in data
    (target / filename).write_bytes(data)
    records.append(dict(file=filename, source=str(source.relative_to(root)),
                        byte_start=offset, byte_end_exclusive=offset+len(data),
                        sha256=hashlib.sha256(data).hexdigest()))
for stem in ('insert_data','edit_data'):
    path = root/'inpatient'/(stem+'.php')
    raw = path.read_bytes()
    blocks = [m for m in re.finditer(rb'<script\b[^>]*>(.*?)</script>',raw,re.S|re.I)
              if b'function calPatientPT' in m[1] or b'function chkData' in m[1]]
    assert len(blocks)==2
    for name, block in zip(('counts','validation'),blocks):
        extract(path,stem+'-'+name+'.js',block[1],block.start(1))
for name in ['dp.js','jquery-1.4.4.min.js','jquery-ui-1.8.10.offset.datepicker.min.js']:
    path=root/'inpatient/js'/name
    extract(path,name,path.read_bytes(),0)
print(json.dumps(records,indent=2))
