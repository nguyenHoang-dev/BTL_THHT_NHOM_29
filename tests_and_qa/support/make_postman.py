import json
from pathlib import Path
out=Path(__file__).resolve().parents[1]
variables=[{'key':'academic','value':'http://127.0.0.1:5000'},{'key':'finance','value':'http://127.0.0.1:5001'},{'key':'finance_new','value':'http://127.0.0.1:5002'},{'key':'rabbit','value':'http://127.0.0.1:15672'},{'key':'queue','value':'finance.tuition.queue'},{'key':'rabbit_user','value':'guest'},{'key':'rabbit_pass','value':'guest'},{'key':'event_id','value':''}]
pay={'ma_sv':'B24DCCC232','ma_hoc_phan':'INT1434'}
def req(name,base,path,method='GET',body=None,status=200,extra='',description='',auth=False):
    scripts=[f'pm.test("HTTP {status}", () => pm.response.to.have.status({status}));','console.log("client_ms", pm.response.responseTime);']
    if extra:scripts.append(extra)
    r={'method':method,'header':[], 'url':'{{'+base+'}}'+path,'description':description}
    if body is not None:r.update(header=[{'key':'Content-Type','value':'application/json'}],body={'mode':'raw','raw':json.dumps(body,ensure_ascii=False,indent=2),'options':{'raw':{'language':'json'}}})
    if auth:r['auth']={'type':'basic','basic':[{'key':'username','value':'{{rabbit_user}}','type':'string'},{'key':'password','value':'{{rabbit_pass}}','type':'string'}]}
    return {'name':name,'request':r,'event':[{'listen':'test','script':{'type':'text/javascript','exec':scripts}}]}
def reset():return [req('Reset Academic','academic','/api/v1/admin/reset','POST',{}),req('Reset Finance','finance','/api/v1/admin/reset','POST',{})]
def reg(v,code,label='',check=''):
    extra='const b=pm.response.json(); console.log("latency_ms",b.latency_ms, "error",b.error_type,b.error_message); '
    if v=='B':extra+='pm.test("Canonical event",()=>pm.expect(b.canonical_event.data.credits).to.eql(3)); pm.collectionVariables.set("event_id", b.canonical_event.event_id); '
    if code==502:extra+='pm.test("FAILED",()=>pm.expect(b.status).to.eql("FAILED")); '
    return req(v+' '+label,'academic',f'/api/v1/version-{v.lower()}/register','POST',pay,code,extra+check)
def fees(base='finance',extra='',desc='Chờ Adapter ghi sổ rồi gửi request.'):
    return req('Kiểm tra sổ cái',base,'/api/v1/fees',extra='const b=pm.response.json(); console.log(b); '+extra,description=desc)
def config(d):return req('Thiết lập biến động','finance','/api/v1/simulation/config','POST',d)
def folder(name,items,desc):return {'name':name,'description':desc,'item':items}
bcheck='pm.test("B event in ledger",()=>pm.expect(b.items.some(x=>x.ma_giao_dich===pm.collectionVariables.get("event_id"))).to.be.true); '
connection='pm.test("ConnectionError",()=>pm.expect(b.error_type).to.include("ConnectionError"));'
q=req('RabbitMQ queue đang chờ','rabbit','/api/queues/%2F/{{queue}}',extra='const b=pm.response.json(); pm.test("2 messages, durable",()=>{pm.expect(b.messages).to.eql(2);pm.expect(b.durable).to.eql(true);});',auth=True)
items=[folder('0. Reset & Baseline',reset()+[reg('A',201),reg('B',202),fees(extra=bcheck+'pm.test("2 khoản 1.500.000",()=>{pm.expect(b.count).to.eql(2);pm.expect(b.items.every(x=>x.tong_hoc_phi===1500000)).to.be.true;});')],'Chạy tuần tự, chờ queue rỗng trước reset; không dùng Runner liên tục cho thao tác thủ công.'),
folder('1. Đổi địa chỉ Port',reset()+[reg('A',502,'port 5001 tắt',connection),reg('B',202,'port 5002'),fees('finance_new',bcheck)],'Sau reset: Ctrl+C Finance, chạy --port 5002. Gửi A và B, sau đó sửa FINANCE_TARGET_URL trong .env sang 5002. Chờ đồng bộ, kiểm tra sổ. Khôi phục port 5001 và .env trước folder 2.'),
folder('2. Đổi Schema dữ liệu',reset()+[config({'schema_mode':'v2_total_credits'}),reg('A',502,'schema','pm.test("Finance 400",()=>pm.expect(b.coupling_trace.finance_http_status).to.eql(400)); pm.test("KeyError",()=>pm.expect(b.error_type).to.include("total_credits"));'),reg('B',202),fees(extra=bcheck)],'Sau B, sửa FINANCE_CREDITS_FIELD_NAME=total_credits trong .env; chờ queue rỗng. Khôi phục mapping so_tin trước folder 3.'),
folder('3. Tăng độ trễ 10s',reset()+[config({'schema_mode':'v1_so_tin','delay_seconds':10}),reg('A',201,'delay','pm.test("A latency >= 10s",()=>pm.expect(b.latency_ms).to.be.at.least(10000)); pm.collectionVariables.set("a_delay",b.latency_ms);'),reg('B',202,'delay','pm.test("B nhanh hơn A",()=>pm.expect(b.latency_ms).to.be.below(Number(pm.collectionVariables.get("a_delay"))));'),fees(extra=bcheck)],'Chờ B xử lý tối thiểu 10s hoặc poll; không reset khi message đang chờ.'),
folder('4. Tắt/Bật Finance',reset()+[reg('A',502,'offline 1',connection),reg('A',502,'offline 2',connection),reg('B',202,'offline 1'),reg('B',202,'offline 2'),q,fees(extra='pm.test("Chỉ 2 bản B",()=>{pm.expect(b.count).to.eql(2);pm.expect(b.items.every(x=>x.nguon_tao==="VERSION_B_ADAPTER")).to.be.true;});')],'Sau reset, dừng Finance hoàn toàn; gửi 4 yêu cầu, chờ queue metrics cập nhật, chụp Management. Bật Finance 5001, chờ queue rỗng rồi kiểm tra sổ.'),
folder('5. Đổi quy tắc đơn giá',reset()+[req('Đổi đơn giá 650.000','finance','/api/v1/pricing','POST',{'don_gia_tin_chi':650000}),reg('A',201),reg('B',202),fees(extra='const a=b.items.find(x=>x.nguon_tao==="VERSION_A_DIRECT");const z=b.items.find(x=>x.ma_giao_dich===pm.collectionVariables.get("event_id")); pm.test("A sai, B đúng",()=>{pm.expect(a.tong_hoc_phi).to.eql(1500000);pm.expect(a.canh_bao_nghiep_vu).to.be.ok;pm.expect(z.tong_hoc_phi).to.eql(1950000);});')],'Benchmark Python phát lại cùng event_id qua AMQP để kiểm chứng idempotency. Không gọi register lần nữa vì nó tạo event mới.')]
obj={'info':{'name':'Chủ đề 10 – SV3 – A/B QA','description':'Thực hiện thủ công từng request; kiểm tra điều kiện trước khi reset. Chỉ chạy trên dữ liệu demo. Phiên bản B cần publisher đã triển khai.','schema':'https://schema.getpostman.com/json/collection/v2.1.0/collection.json'},'variable':variables,'item':items}
(out/'Chu_de_10_Postman_Collection.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
