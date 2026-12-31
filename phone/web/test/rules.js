// Who can read and write what, against the real rules in database.sql.
const B='http://127.0.0.1:'+(process.env.PORT||4798),me='11111111-1111-1111-1111-111111111111',you='22222222-2222-2222-2222-222222222222';
(async()=>{let bad=0;const ok=(n,v)=>{if(!v)bad++;console.log(v?'ok  ':'FAIL',n);};await fetch(B+'/ctl?wipe');
 const go=async(p,o={})=>{const r=await fetch(B+p,o);return{s:r.status,j:await r.json().catch(()=>null)};},inn=async e=>(await go('/auth/v1/token?grant_type=password',{method:'POST',body:JSON.stringify({email:e,password:'test-only'})})).j.access_token,A=await inn('me@example.com'),O=await inn('other@example.com');
 const put=(tok,u,id,data)=>go('/rest/v1/phone_docs?x',{method:'POST',headers:tok?{authorization:'Bearer '+tok}:{},body:JSON.stringify([{user_id:u,col:'',id,data,gone:false}])}),get=tok=>go('/rest/v1/phone_docs?rev=gt.0&limit=50',{headers:tok?{authorization:'Bearer '+tok}:{}}),rpc=(f,b,k='test-key')=>go('/rest/v1/rpc/'+f,{method:'POST',body:JSON.stringify({k,...b})});
 ok('the owner can save',(await put(A,me,'a1',{id:'a1',k:'ask',st:'sent',title:'open the calculator'})).s===201);ok('and read',(await get(A)).j.length===1);
 ok('another account cannot read',!((await get(O)).j?.length));ok('nor save, even as itself',(await put(O,you,'x',{k:'ask'})).s===403);ok('nor in the name of the owner',(await put(O,me,'x',{k:'ask'})).s===403);ok('without a sign-in nothing opens',(await get('')).s===403);
 ok('the laptop reads the request',(await rpc('phone_ideas',{})).j.length===1);ok('a wrong key reads nothing',(await rpc('phone_ideas',{},'wrong')).s===403);
 await put(A,me,'n1',{id:'n1',k:'note',title:'private note'});ok('the laptop sees requests only',(await rpc('phone_ideas',{})).j.every(x=>x.kind==='ask'));
 ok('the laptop may send the screenshot',(await rpc('phone_feed',{docs:[{col:'lists/know',id:'jarvisshot',data:{at:1,img:''}}]})).j===1);ok('and nothing else',(await rpc('phone_feed',{docs:[{col:'',id:'a1',data:{k:'ask'}}]})).s!==200);
 ok('the laptop can answer',(await rpc('phone_idea',{idea:'a1',answer:{st:'done',reply:'{}'}})).j===1);ok('but not change the question',(await get(A)).j.find(x=>x.id==='a1').data.title==='open the calculator');
 await fetch(B+'/ctl?wipe');console.log(bad?'FAIL':'all rules hold');process.exit(bad?1:0)})();
