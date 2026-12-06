#!/usr/bin/env python3
"""Run on a dedicated local test machine. Uses isolated project/DB and unique RabbitMQ queue."""
import argparse, csv, html, json, os, shutil, socket, subprocess, sys, tempfile, time, uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
import requests

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
A='http://127.0.0.1:5000'; M='http://127.0.0.1:15672'
PAY={'ma_sv':'B24DCCC232','ma_hoc_phan':'INT1434'}
CASES={'kb0':'Baseline','kb1':'Đổi port 5001 → 5002','kb2':'Đổi schema total_credits','kb3':'Delay 10s','kb4':'Finance offline / recovery','kb5':'Đổi đơn giá + idempotency'}

class Runner:
    def __init__(self,args):
        self.args=args; self.out=HERE/'evidence'/datetime.now().strftime('run_%Y%m%d_%H%M%S_%f'); self.out.mkdir(parents=True)
        self.temp=tempfile.TemporaryDirectory(prefix='sv3-qa-'); self.root=Path(self.temp.name)
        for d in ('services','middleware_adapter'): shutil.copytree(ROOT/d,self.root/d,ignore=shutil.ignore_patterns('__pycache__','.env'))
        self.procs={}; self.rows=[]; self.checks=[]; self.port=5001; self.field='so_tin'; self.case='setup'; self.browser=None; self.play=None
        suffix=uuid.uuid4().hex[:8]; self.queue=f'finance.tuition.queue.qa.{suffix}'; self.exchange=f'academic.events.qa.{suffix}'
        self.session=requests.Session(); self.session.trust_env=False
        self.auth=(os.getenv('RABBITMQ_USER','guest'),os.getenv('RABBITMQ_PASS','guest'))
        self.env=dict(os.environ, PYTHONUNBUFFERED='1', RABBITMQ_HOST='127.0.0.1', RABBITMQ_PORT='5672',RABBITMQ_USER=self.auth[0],RABBITMQ_PASS=self.auth[1],RABBITMQ_EXCHANGE=self.exchange,RABBITMQ_QUEUE=self.queue,RABBITMQ_ROUTING_KEY='course.registered',ACADEMIC_PORT='5000',FINANCE_PORT='5001',FINANCE_SCHEMA_MODE='v1_so_tin',FINANCE_DELAY_SECONDS='0',FINANCE_SIMULATE_DOWN='false')
        self.write_env()
        publisher=self.root/'services/academic_service/version_b_publisher.py'
        if args.qa_publisher:
            with publisher.open('a',encoding='utf-8') as f: f.write('\n\n'+(HERE/'support/qa_publisher.py').read_text(encoding='utf-8'))
        self.save('metadata',{'timestamp':datetime.now().astimezone().isoformat(),'os':Path('/etc/os-release').read_text() if Path('/etc/os-release').exists() else sys.platform,'publisher':'QA override in isolated copy' if args.qa_publisher else 'original SV2','queue':self.queue,'exchange':self.exchange,'python':sys.version})
    def write_env(self):
        # Adapter hot-reloads the .env in its isolated project.
        self.env.update(FINANCE_TARGET_URL=f'http://127.0.0.1:{self.port}/api/v1/create-fee',FINANCE_CREDITS_FIELD_NAME=self.field)
        keys=['RABBITMQ_HOST','RABBITMQ_PORT','RABBITMQ_USER','RABBITMQ_PASS','RABBITMQ_EXCHANGE','RABBITMQ_QUEUE','RABBITMQ_ROUTING_KEY','FINANCE_TARGET_URL','FINANCE_CREDITS_FIELD_NAME']
        (self.root/'.env').write_text('\n'.join(f'{k}={self.env[k]}' for k in keys)+'\n')
    def save(self,name,obj): (self.out/f'{name}.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
    def log(self,msg):
        print(msg,flush=True)
        with (self.out/f'{self.case}_terminal.log').open('a',encoding='utf-8') as f: f.write(str(msg)+'\n')
    def request(self,method,url,body=None,auth=None):
        t=time.perf_counter(); r=self.session.request(method,url,json=body,auth=auth,timeout=40); ms=round((time.perf_counter()-t)*1000,2)
        return r.status_code,r.json(),ms
    def post(self,url,body=None):
        code,data,_=self.request('POST',url,body or {}); assert code in (200,201,202),(code,data); return data
    def get(self,url):
        code,data,_=self.request('GET',url); assert code==200,(code,data); return data
    def check(self,name,ok,detail=''):
        self.checks.append({'case':self.case,'check':name,'pass':bool(ok),'detail':str(detail)}); self.log(f'[{"PASS" if ok else "FAIL"}] {name} {detail}'); return bool(ok)
    def wait(self,fn,seconds=45):
        until=time.monotonic()+seconds; last=None
        while time.monotonic()<until:
            try:
                last=fn()
                if last: return last
            except (requests.RequestException,AssertionError): pass
            time.sleep(.5)
        raise RuntimeError(f'Timeout polling; last={last}')
    def start(self,name,module,*params):
        f=(self.out/f'{name}_process.log').open('a',encoding='utf-8'); p=subprocess.Popen([sys.executable,'-u','-m',module,*params],cwd=self.root,env=self.env,stdout=f,stderr=subprocess.STDOUT); f.close(); self.procs[name]=p
    def stop(self,name):
        p=self.procs.pop(name,None)
        if p and p.poll() is None:
            p.terminate()
            try: p.wait(5)
            except subprocess.TimeoutExpired: p.kill(); p.wait()
    def finance(self,port):
        self.stop('finance'); self.start('finance','services.finance_service.app','--port',str(port)); self.wait(lambda:self.get(f'http://127.0.0.1:{port}/api/v1/health'),15)
    def adapter(self): self.start('adapter','middleware_adapter.adapter_service'); self.wait(lambda:self.queue_info().get('consumers',0)>=1,20)
    def qurl(self): return M+'/api/queues/%2F/'+quote(self.queue,safe='')
    def queue_info(self):
        code,data,_=self.request('GET',self.qurl(),auth=self.auth); return data if code==200 else {}
    def queue_empty(self):
        q=self.queue_info(); return bool(q) and q.get('messages',-1)==0 and q.get('messages_unacknowledged',-1)==0
    def fees(self,port=5001): return self.get(f'http://127.0.0.1:{port}/api/v1/fees')['items']
    def reset(self):
        self.wait(self.queue_empty); self.post(A+'/api/v1/admin/reset'); self.post('http://127.0.0.1:5001/api/v1/admin/reset'); self.port=5001; self.field='so_tin'; self.write_env()
    def reg(self,version,expected,label=''):
        code,data,wall=self.request('POST',A+f'/api/v1/version-{version.lower()}/register',PAY)
        row={'case':self.case,'label':label,'version':version,'http':code,'latency_ms':data.get('latency_ms'),'wall_ms':wall,'status':data.get('status'),'finance_http':data.get('coupling_trace',{}).get('finance_http_status'),'error_type':data.get('error_type'),'error_message':data.get('error_message') or data.get('message'),'event_id':data.get('canonical_event',{}).get('event_id'),'response':data}
        self.rows.append(row); self.log(f'{version} {label}: HTTP {code} | latency_ms={row["latency_ms"]} | client_ms={wall} | {row["status"]} | {row["error_type"] or ""}');
        if row['error_message']: self.log(row['error_message'])
        self.check(f'{version} {label} HTTP {expected}',code==expected)
        return row
    def match(self,ids,port=5001):
        if not all(ids): return []
        self.wait(lambda:set(ids)<= {r['ma_giao_dich'] for r in self.fees(port)},60)
        return [r for r in self.fees(port) if r['ma_giao_dich'] in ids]
    def picture(self,name,url=None,logfile=None):
        if not self.args.screenshots: return
        try:
            if not self.browser:
                from playwright.sync_api import sync_playwright
                self.play=sync_playwright().start(); self.browser=self.play.chromium.launch(headless=True)
            page=self.browser.new_page(viewport={'width':1600,'height':1000},device_scale_factor=1)
            try:
                if logfile:
                    body=logfile.read_text(encoding='utf-8'); page.set_content('<meta charset="utf-8"><body style="background:#24152b;color:#fff;font:18px monospace;padding:28px"><h2>Log thực nghiệm — '+html.escape(logfile.name)+'</h2><p>Ảnh render từ log gốc; không phải ảnh chụp ứng dụng Terminal.</p><pre style="white-space:pre-wrap">'+html.escape(body)+'</pre>')
                elif url.startswith(M):
                    page.goto(M,wait_until='domcontentloaded'); page.locator('input[name="username"]').fill(self.auth[0]); page.locator('input[name="password"]').fill(self.auth[1]); page.locator('input[type="submit"]').click(); page.wait_for_timeout(1800); page.goto(url); page.wait_for_timeout(3000)
                    if self.queue not in page.locator('body').inner_text(): raise RuntimeError('Queue not visible; screenshot not saved')
                else: page.goto(url,wait_until='networkidle')
                page.screenshot(path=str(self.out/f'{name}.png'),full_page=True)
            finally: page.close()
        except Exception as e: self.log(f'SCREENSHOT ERROR {name}: {e}')
    def finish_case(self,port=5001):
        self.save(self.case+'_registrations',self.get(A+'/api/v1/registrations')); self.save(self.case+'_fees',self.fees(port)); self.picture(self.case+'_academic_dashboard',A); self.picture(self.case+'_finance_dashboard',f'http://127.0.0.1:{port}'); self.picture(self.case+'_terminal_log',logfile=self.out/f'{self.case}_terminal.log')
    def run(self):
        for p in (5000,5001,5002):
            with socket.socket() as s:
                if s.connect_ex(('127.0.0.1',p))==0: raise RuntimeError(f'Port {p} busy. Stop existing demo processes; no data overwritten.')
        import flask, pika, dotenv # preflight
        code,_,_=self.request('GET',M+'/api/overview',auth=self.auth); assert code==200,'RabbitMQ Management not accessible'
        self.start('academic','services.academic_service.app','--port','5000'); self.wait(lambda:self.get(A+'/api/v1/health'),15); self.finance(5001); self.adapter()
        for self.case in CASES:
            self.log(f'=== {self.case} | {CASES[self.case]} ==='); self.reset()
            if self.case=='kb0':
                a=self.reg('A',201); b=self.reg('B',202)
                if not b['event_id']: self.finish_case(); raise RuntimeError('Publisher B chưa hoạt động. Chạy lại với --qa-publisher hoặc nhận mã SV2 hoàn chỉnh.')
                self.match([b['event_id']]); self.check('2 công nợ 1.500.000',len(self.fees())==2 and all(r['tong_hoc_phi']==1500000 for r in self.fees()))
            elif self.case=='kb1':
                self.finance(5002); a=self.reg('A',502); self.check('A ConnectionError','ConnectionError' in (a['error_type'] or '')); b=self.reg('B',202); self.port=5002; self.write_env(); self.check('B đồng bộ sau đổi URL',len(self.match([b['event_id']],5002))==1); self.finish_case(5002); self.finance(5001); self.port=5001; self.write_env(); continue
            elif self.case=='kb2':
                self.post('http://127.0.0.1:5001/api/v1/simulation/config',{'schema_mode':'v2_total_credits'}); a=self.reg('A',502); self.check('Finance HTTP 400 / KeyError',a['finance_http']==400 and 'total_credits' in (a['error_type'] or '')); b=self.reg('B',202); self.field='total_credits'; self.write_env(); self.check('B đồng bộ sau đổi mapping',len(self.match([b['event_id']]))==1)
            elif self.case=='kb3':
                self.post('http://127.0.0.1:5001/api/v1/simulation/config',{'delay_seconds':10}); a=self.reg('A',201); b=self.reg('B',202); self.check('A >= 10s',a['wall_ms']>=10000); self.check('B nhanh hơn A',b['wall_ms']<a['wall_ms']); self.check('B cuối cùng ghi sổ',len(self.match([b['event_id']]))==1)
            elif self.case=='kb4':
                self.stop('finance'); a=[self.reg('A',502,str(i+1)) for i in range(2)]; b=[self.reg('B',202,str(i+1)) for i in range(2)]; ids=[r['event_id'] for r in b]; q=self.wait(lambda:(q if (q:=self.queue_info()).get('messages',0)==2 else None),30); self.save('kb4_queue_offline',q); self.check('2 thông điệp (ready + unacked), durable',q.get('messages')==2 and q.get('durable') is True); self.picture('kb4_rabbitmq_offline',M+'/#/queues/%2F/'+quote(self.queue,safe='')); self.picture('kb4_academic_offline',A); self.finance(5001); self.match(ids); self.check('Chỉ 2 giao dịch B được phục hồi',len(self.fees())==2 and {x['ma_giao_dich'] for x in self.fees()}==set(ids)); self.wait(self.queue_empty); self.save('kb4_queue_recovered',self.queue_info()); self.picture('kb4_rabbitmq_recovered',M+'/#/queues/%2F/'+quote(self.queue,safe=''))
            elif self.case=='kb5':
                self.post('http://127.0.0.1:5001/api/v1/pricing',{'don_gia_tin_chi':650000}); a=self.reg('A',201); b=self.reg('B',202); recs=self.match([b['event_id']]); fees=self.fees(); aa=[r for r in fees if r['nguon_tao']=='VERSION_A_DIRECT']; self.check('A sai 1.500.000 và cảnh báo',len(aa)==1 and aa[0]['tong_hoc_phi']==1500000 and bool(aa[0]['canh_bao_nghiep_vu'])); self.check('B đúng 1.950.000',len(recs)==1 and recs[0]['tong_hoc_phi']==1950000)
                # Publish identical canonical event again via AMQP, not a new registration.
                import pika
                conn=pika.BlockingConnection(pika.ConnectionParameters('127.0.0.1',credentials=pika.PlainCredentials(*self.auth))); ch=conn.channel(); ch.confirm_delivery(); event=b['response']['canonical_event']; ch.basic_publish(exchange=self.exchange,routing_key='course.registered',mandatory=True,body=json.dumps(event).encode(),properties=pika.BasicProperties(delivery_mode=2,correlation_id=event['event_id'])); conn.close(); self.wait(lambda: 'IDEMPOTENT REPLAY' in (self.out/'adapter_process.log').read_text(encoding='utf-8',errors='replace'),60); self.wait(self.queue_empty); self.check('Replay cùng event_id không cộng trùng',len(self.fees())==2); self.save('kb5_replay_event',event)
            self.finish_case()
    def close(self):
        for name in list(self.procs): self.stop(name)
        if self.browser: self.browser.close()
        if self.play: self.play.stop()
        self.save('results',self.rows); self.save('assertions',self.checks)
        fields=['case','label','version','http','latency_ms','wall_ms','status','finance_http','error_type','error_message','event_id']
        with (self.out/'results.csv').open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore'); w.writeheader(); w.writerows(self.rows)
        lines=['# Kết quả đo thực tế – '+self.out.name,'','Publisher: '+('QA override' if self.args.qa_publisher else 'SV2 gốc'),'','| Kịch bản | Bản | HTTP | latency_ms | client_ms | Finance HTTP | Lỗi |','|---|---|---|---|---|---|---|']
        for r in self.rows: lines.append('| '+' | '.join(str(r.get(k) if r.get(k) is not None else '—').replace('|','/').replace('\n',' ') for k in ['case','version','http','latency_ms','wall_ms','finance_http','error_type'])+' |')
        lines+=['','## Kiểm chứng']+[f'- {c["case"]}: {"PASS" if c["pass"] else "FAIL"} — {c["check"]}' for c in self.checks]
        (self.out/'bang_so_lieu_thuc_te.md').write_text('\n'.join(lines),encoding='utf-8'); self.temp.cleanup(); print('Evidence:',self.out)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--qa-publisher',action='store_true',help='Use QA publisher in temp copy only'); p.add_argument('--screenshots',action='store_true'); args=p.parse_args(); r=Runner(args)
    ok=False
    try: r.run(); ok=all(c['pass'] for c in r.checks)
    except Exception as exc: r.log(f'BLOCKED/ERROR: {type(exc).__name__}: {exc}')
    finally: r.close()
    return 0 if ok else 1
if __name__=='__main__': raise SystemExit(main())
