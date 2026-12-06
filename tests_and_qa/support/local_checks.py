"""Independent component tests: real HTTP client against stdlib fixture, SQLite and publisher stub. NOT E2E."""
import json, sys, time, tempfile, threading, socket, platform
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from services.academic_service import version_a_client as a
from services.academic_service.version_b_publisher import build_canonical_course_registered_event,publish_course_registered_event
from services.finance_service import db
OUT=ROOT/'tests_and_qa/evidence/local_checks'; OUT.mkdir(parents=True,exist_ok=True)
class Handler(BaseHTTPRequestHandler):
    mode='baseline'
    def log_message(self,*args): pass
    def do_POST(self):
        payload=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if self.mode=='schema': code=400; result={'error':"KeyError: 'total_credits'",'detail':'Fixture requires total_credits'}
        else:
            if self.mode=='delay': time.sleep(10)
            code=201; result={'record':{'tong_hoc_phi':payload['hoc_phi']}}
        data=json.dumps(result).encode(); self.send_response(code); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)
rows=[]
def record(case,fn):
    t=time.perf_counter(); r=fn(); ms=round((time.perf_counter()-t)*1000,2); line={'case':case,'elapsed_ms':ms,**r}; rows.append(line); print(json.dumps(line,ensure_ascii=False),flush=True)
def call():
    r=a.sync_tuition_version_a(ma_sv='B24DCCC232',ma_hoc_phan='INT1434',hoc_ky='2026-1',so_tin=3)
    return {'success':r.success,'finance_http':r.http_status,'error_type':r.error_type,'error_message':r.error_message,'sent_payload':r.sent_payload}
print('LOCAL COMPONENT CHECKS ONLY | '+platform.platform(),flush=True)
server=ThreadingHTTPServer(('127.0.0.1',0),Handler); port=server.server_port; a.HARDCODED_FINANCE_API_URL=f'http://127.0.0.1:{port}/api/v1/create-fee'; threading.Thread(target=server.serve_forever,daemon=True).start()
for case,mode in [('kb0','baseline'),('kb2','schema'),('kb3','delay')]:
    Handler.mode=mode; record(case,call)
server.shutdown(); server.server_close(); record('kb1/kb4 connection refused',call)
def canonical():
    event=build_canonical_course_registered_event(event_id='qa-local-test',student_id='B24DCCC232',course_code='INT1434',semester='2026-1',credits=3)
    try: publish_course_registered_event(event)
    except NotImplementedError as e: return {'event':event,'exception':type(e).__name__,'message':str(e)}
    return {'event':event,'note':'Publisher did not raise NotImplementedError'}
record('B publisher source check',canonical)
def sqlite():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'finance.db'; db.init_finance_db(p); old=db.get_unit_price(db_path=p); db.update_unit_price(650000,db_path=p); new=db.get_unit_price(db_path=p)
        return {'old_unit_price':old,'new_unit_price':new,'academic_hardcoded':a.HARDCODED_DON_GIA_TIN_CHI,'computed_A':3*a.HARDCODED_DON_GIA_TIN_CHI,'computed_Finance':3*new,'note':'Direct SQLite and arithmetic only, not HTTP or B delivery'}
record('kb5 pricing component',sqlite)
(OUT/'results.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False),encoding='utf-8')
