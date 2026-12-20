# GLB -> glTF JSON with the binary chunk inlined as a base64 data URI (artifacts serve .json, not .glb)
import sys, json, struct, base64
for src in sys.argv[2:]:
    b = open(src, 'rb').read(); assert b[:4] == b'glTF'
    n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); o = 20 + n
    ln = struct.unpack('<I', b[o:o + 4])[0]; binc = b[o + 8:o + 8 + ln]
    j['buffers'][0]['uri'] = 'data:application/octet-stream;base64,' + base64.b64encode(binc).decode()
    out = sys.argv[1] + '/' + src.split('/')[-1].replace('.glb', '.json')
    open(out, 'w').write(json.dumps(j, separators=(',', ':'))); print(out, len(open(out).read()) // 1024, 'KB')
