
'use strict'
// Run with node --test tests/test_client.cjs. No HTTP requests or package install.
const {test}=require('node:test')
const assert=require('node:assert/strict')
const {readFileSync}=require('node:fs')
const {join}=require('node:path')
const {randomUUID}=require('node:crypto')
const vm=require('node:vm')
const app=readFileSync(join(__dirname,'../client/app.js'),'utf8').split('// Browser startup')[0]

function fixture() {
  const requests=[], sheet={
    open:false,innerHTML:'',querySelector(){return null},
    showModal(){this.open=true},close(){this.open=false}
  }
  const el={value:'',readOnly:false}
  const document={querySelector:s=>s==='#sheet'?sheet:el}
  const env=vm.createContext({
    document,crypto:{randomUUID},AbortSignal,
    fetch:async(url,opts)=>{
      requests.push({url,...opts})
      return {ok:true,json:async()=>({id:'x'})}
    }
  })
  const run=source=>vm.runInContext(source,env)
  run(app)
  run(`db={
    revision:1, runs:[],threads:[],memories:[],
    nodes:[{id:'a',name:'电脑',online:true,providers:['codex','api']},
      {id:'b',name:'工作机',online:true,providers:['local']},
      {id:'off',online:false,providers:['local']},{id:'gone',revoked:true,online:true,providers:['codex']}],
    bots:[{id:'he',name:'阿禾',role:'统筹'},{id:'lan',name:'阿岚',role:'创意'},{id:'zhou',name:'老周',role:'复核'}],
    projects:[{id:'p',name:'项目',team:['lan','he']}]
  };view={page:'new',project_id:'p',bot_id:'lan'}`)
  return {run,requests,sheet}
}

test('默认离线通道，排除离线和撤销设备，不自动选付费 API',()=>{
  const {run}=fixture()
  assert.equal(run('draft().route'),'b/local')
  assert.equal(run('routes().length'),3)
  assert.equal(run('allowed(context()).join()'),'lan,he')
  assert.equal(run('allowed(null).length'),3)
  run("drafts.clear();db.nodes=db.nodes.slice(0,1);db.nodes[0].providers=['api']")
  assert.equal(run('draft().route'),'')
})

test('同话题同内容重试使用原请求编号，修改选项后换编号',()=>{
  const {run}=fixture()
  const first=run("draft().text=' 问题 ';payload(draft(),route(draft()))")
  assert.equal(first.text,'问题')
  assert.equal(first.allow_paid,undefined)
  assert.equal(first.use_memory,false)
  assert.equal(run('payload(draft(),route(draft())).request_id'),first.request_id)
  assert.notEqual(run('draft().use_memory=true;payload(draft(),route(draft())).request_id'),first.request_id)
  run("view={page:'new',project_id:null,bot_id:'lan'}")
  assert.equal(run('draft().text'),'')
})

test('付费和单次复核必须确认，提交仅对当前问题生效',async()=>{
  const {run,sheet,requests}=fixture()
  await run(`Object.assign(draft(),{text:'问题',route:'a/api',reviewer_id:'he'})
    sync=async()=>true;startSend()`)
  assert.equal(requests.length,0)
  assert.match(sheet.innerHTML,/allow_paid/)
  assert.match(sheet.innerHTML,/复核一次/)
  await assert.rejects(run('dialogTask({has:()=>false})'),/确认付费/)
  assert.equal(requests.length,0)
  await run("dialogTask({has:key=>key==='allow_paid'})")
  assert.equal(requests.length,2)
  assert.equal(requests[0].url,'/api/threads')
  assert.equal(requests[1].url,'/api/threads/x/send')
  assert.equal(requests[1].headers['X-Bros'],'1')
  const body=JSON.parse(requests[1].body)
  assert.equal(body.allow_paid,true)
  assert.equal(body.reviewer_id,'he')
  assert.equal(run('draft().reviewer_id'),'')
  assert.equal(run('draft().text'),'')
  assert.equal(run('drafts.size'),1)
})

test('创建话题成功但发送超时可继续重试，不重复创建话题',async()=>{
  const {run,requests}=fixture()
  await assert.rejects(run(`draft().text='标题';sync=async()=>true
    const okFetch=fetch;fetch=async(url,opts)=>{
      const result=await okFetch(url,opts)
      if(url.endsWith('/send')) throw Error()
      return result
    };startSend()`),/回执/)
  assert.equal(run('draft().text'),'标题')
  await run('fetch=okFetch;startSend()')
  assert.equal(requests.length,3)
  assert.equal(requests[1].body,requests[2].body)
})

test('查询额度只由手动操作触发，缺失不显示为零，重置或五分钟后一律隐藏数字',async()=>{
  const {run,requests}=fixture()
  run(`const device=db.nodes[0]
    device.providers.push('agy')
    device.quota={at:1000,providers:{codex:[
      {label:'短时',remaining:41,reset:1020},{label:'每周',remaining:0,reset:null},
      {label:'空值',remaining:null,reset:null}]}}
  `)
  const html=run('quotaPanel(device,1001)')
  assert.match(html,/剩余 41%/)
  assert.match(html,/剩余 0%/)
  assert.match(html,/空值　<b>暂无数据/)
  assert.match(html,/Antigravity · 暂无数据/)
  assert.doesNotMatch(run('quotaPanel(device,1020)'),/41%/)
  assert.doesNotMatch(run('quotaPanel(device,1300)'),/%/)
  assert.match(run('quotaPanel(device,1300)'),/已过期/)
  assert.equal(requests.length,0)
  await run("sync=async()=>true;act({dataset:{act:'quota:a'}})")
  assert.equal(requests[0].url,'/api/nodes/a/quota')
  run('device.quota_pending=true')
  assert.match(run('quotaPanel(device,1200)'),/disabled/)
  await run("act({dataset:{act:'quota:a'}})")
  assert.equal(requests.length,1)
})

test('数据内容仅作文本显示，版本切换等待草稿和活动任务',()=>{
  const {run}=fixture()
  assert.doesNotMatch(run("message({role:'assistant',bot_id:'lan',text:'<img src=x>'})"),/<img/)
  assert.doesNotMatch(run("db.bots[0].role='<b>注入</b>';bots()"),/<b>注入/)
  assert.equal(run('reloadSafe()'),true)
  assert.equal(run("draft().text='草稿';reloadSafe()"),false)
  assert.equal(run("draft().text='';db.runs=[{status:'running'}];reloadSafe()"),false)
  assert.equal(run("db.runs[0].status='cancelled';reloadSafe()"),true)
})


test('首页、项目树与历史轨迹能呈现 10 个并行话题',()=>{
  const {run}=fixture()
  run(`db.threads=Array.from({length:10},(_,i)=>({
    id:'t'+i,title:'任务'+i,project_id:i%2?'p':null,bot_id:i%2?'lan':'he',updated_at:500-i
  }))
  db.runs=db.threads.map((t,i)=>({
    id:'r'+i,status:'running',thread_id:t.id,bot_id:t.bot_id,node_id:'b',
    kind:'answer',created_at:500-i,updated_at:500-i,provider:'local'
  }))
  detail={messages:[],events:[]}`)
  assert.match(run('home()'),/进行中<b>10/)
  assert.match(run("view={page:'project',id:'p'};projectPage()"),/5 个对话/)
  assert.match(run('privatePage()'),/任务8/)
  assert.match(run("view={page:'thread',id:'t1'};chat()"),/cancel:r1/)
  assert.match(run("traceBody('r1')"),/离线整理/)
  assert.match(run('composer()'),/等待当前任务结束/)
  assert.equal(run("sidebar();($('#rail').innerHTML.match(/data-act=\"thread:/g)||[]).length"),10)
  for(const render of ['bots()','memory()','nodes()',"(view={id:'lan'},profile())"]) {
    assert.doesNotMatch(run(render),/undefined/)
  }
})

function routedFixture() {
  const env=fixture()
  env.run(`db.nodes.push({id:'d',name:'书房 <Mac>',online:true,providers:['codex','agy','kimi']})
    db.routing={
      codex:{node_id:'a',reason:'设备空闲'},agy:{node_id:'d',reason:'有可用额度'},
      kimi:{node_id:null,reason:'设备都在忙'},api:{node_id:'a'},local:{node_id:'b'},gemini:{node_id:'d'}
    }
    sync=async()=>true`)
  return env
}

test('自动选机只提供三种订阅通道，保留默认和原先指定的设备',()=>{
  const {run}=routedFixture()
  assert.equal(run('draft().route'),'b/local')
  assert.equal(run('automaticRoutes().map(r=>r.provider).join()'),'codex,agy,kimi')
  const choices=run('routeOptions(draft())')
  assert.match(choices,/value="b\/local" selected/)
  assert.match(choices,/value="auto\/codex"/)
  assert.doesNotMatch(choices,/auto\/(local|api|gemini)/)
  assert.match(run("describeRoute(route({route:'auto/agy'}))"),/任一支持 Antigravity 的可信设备/)
  run(`db.threads=[{id:'t',bot_id:'he'}]
    db.runs=[{thread_id:'t',node_id:'d',provider:'codex',kind:'answer',model:'example'}]
    view={page:'thread',id:'t'}`)
  assert.equal(run('draft().route'),'d/codex')
  assert.equal(run('draft().model'),'example')
})

test('需主动确认设备，自动选机固定通道、使用默认模型，可同时授权一次复核',async()=>{
  const {run,requests,sheet}=routedFixture()
  await run(`Object.assign(draft(),{text:'问题',route:'auto/agy',reviewer_id:'he',model:'old',use_memory:true});startSend()`)
  assert.equal(requests.length,0)
  assert.match(sheet.innerHTML,/本次发往 书房 &lt;Mac&gt;/)
  assert.match(sheet.innerHTML,/复核一次/)
  assert.match(sheet.innerHTML,/适用的记忆/)
  assert.doesNotMatch(sheet.innerHTML,/allow_paid/)
  await run('dialogTask({})')
  const body=JSON.parse(requests[1].body)
  assert.equal(body.node_id,'auto')
  assert.equal(body.preview_node_id,'d')
  assert.equal(body.provider,'agy')
  assert.equal(body.model,'')
  assert.equal(body.reviewer_id,'he')
  assert.equal(body.allow_paid,undefined)
})

test('设备忙、通道不符或确认时推荐变化均不触发备用发送',async()=>{
  const {run,requests}=routedFixture()
  await assert.rejects(run(`Object.assign(draft(),{text:'问题',route:'auto/kimi'});startSend()`),/设备都在忙/)
  await run("draft().route='auto/codex';startSend()")
  await assert.rejects(run("db.routing.codex.node_id='d';dialogTask({})"),/重新|再次/)
  assert.equal(run("db.routing.codex.node_id='b';route(draft()).preview"),null)
  assert.equal(run('draft().text'),'问题')
  assert.equal(requests.length,0)
})

test('自动发送回执丢失时更换推荐也沿用原请求号，切换固定通道才算新请求',async()=>{
  const {run,requests}=routedFixture()
  await run(`Object.assign(draft(),{text:'问题',route:'auto/codex'})
    const ok=fetch;fetch=async(url,opts)=>{
      const result=await ok(url,opts)
      if(url.endsWith('/send')) throw Error()
      return result
    }
    startSend()`)
  await assert.rejects(run('dialogTask({})'),/回执/)
  await run("db.routing.codex.node_id='d';fetch=ok;startSend()")
  await run("dialogTask({})")
  const first=JSON.parse(requests[1].body), second=JSON.parse(requests[2].body)
  assert.equal(first.preview_node_id,'a')
  assert.equal(second.preview_node_id,'d')
  assert.equal(first.request_id,second.request_id)
  run("draft().text='问题';draft().route='auto/agy'")
  assert.notEqual(run('payload(draft(),route(draft())).request_id'),first.request_id)
})


test('同名设备在手选、自动推荐和发送确认里显示相同的编号末六位',async()=>{
  const {run,sheet}=routedFixture()
  run(`db.nodes[0].name='书房 <Mac>';db.nodes[4].id='123456789abcdef'
    db.routing.agy.node_id='123456789abcdef'
    Object.assign(draft(),{text:'问题',route:'auto/agy'})`)
  assert.match(run('routeOptions(draft())'),/书房 &lt;Mac&gt; · abcdef/)
  assert.match(run('composer()'),/书房 &lt;Mac&gt; · abcdef/)
  await run('startSend()')
  assert.match(sheet.innerHTML,/本次发往 书房 &lt;Mac&gt; · abcdef/)
})

function pairingFixture() {
  const env=fixture()
  env.run(`db.join={mode:'lan',command:'git clone example && ./bros join --fingerprint example',address:'example'}
    let mockNow=1000000, mockTick=null, issued=0
    Date.now=()=>mockNow
    const setInterval=fn=>{mockTick=fn;return 1}
    const clearInterval=()=>{mockTick=null}
    const fetchRecord=fetch
    fetch=async(url,opts)=>{
      await fetchRecord(url,opts)
      issued++
      return {ok:true,json:async()=>({code:'OFFLINE-CODE-'+issued,pairing_id:'match-'+issued,expires_at:mockNow/1000+300})}
    }`)
  return env
}

test('新 Mac 安装命令与一次性码分开，只在点击后生成，过期即移除且可重取',async()=>{
  const {run,requests,sheet}=pairingFixture()
  await run('pair()')
  assert.match(sheet.innerHTML,/git clone example &amp;&amp; \.\/bros join/)
  assert.match(sheet.innerHTML,/Git 和 uv/)
  assert.equal(requests.length,0)
  await run("act({dataset:{act:'generateCode'}})")
  assert.equal(requests[0].url,'/api/nodes/pair')
  assert.equal(requests[0].body,'{}')
  assert.doesNotMatch(sheet.innerHTML,/OFFLINE-CODE/)
  assert.match(run("$('#pairStep').innerHTML"),/OFFLINE-CODE-1/)
  assert.equal(run("$('#remaining').textContent"),'剩余 5:00')
  run('mockNow+=300000;mockTick()')
  assert.doesNotMatch(run("$('#pairStep').innerHTML"),/OFFLINE-CODE/)
  assert.match(run("$('#pairStep').innerHTML"),/重新生成/)
  await run('generateCode()')
  assert.match(run("$('#pairStep').innerHTML"),/OFFLINE-CODE-2/)
  run('closeSheet()')
  assert.equal(run('mockTick'),null)
  assert.equal(run('pairing'),null)
})

test('设备接入仅凭服务端 pairing_id 精确匹配，后台与更新状态保留未知',async()=>{
  const {run,sheet}=pairingFixture()
  await run("act({dataset:{act:'pairNow'}})")
  run(`db.nodes.push({id:'new',name:'新设备',providers:['codex'],online:true,pairing_id:'other'})
    refreshPairing()`)
  assert.doesNotMatch(sheet.innerHTML,/设备已接入/)
  assert.match(run("nodeService(node('new'))"),/后台状态未知 · 自动更新状态未知/)
  run(`Object.assign(node('new'),{pairing_id:'match-1',managed:true,auto_update:false})
    refreshPairing()`)
  assert.match(sheet.innerHTML,/设备已接入/)
  assert.match(sheet.innerHTML,/登录后常驻 · 自动更新已关闭/)
  assert.equal(run('mockTick'),null)
  assert.equal(run('pairing'),null)
})

test('本地与旧版服务端接入不展示局域网命令，兼容原有一键取码',async()=>{
  const {run,sheet,requests}=pairingFixture()
  run("db.join={mode:'loopback',command:null,address:null};pair()")
  assert.match(sheet.innerHTML,/SSH/)
  assert.doesNotMatch(sheet.innerHTML,/git clone/)
  assert.equal(requests.length,0)
  await run('delete db.join;pair()')
  assert.match(sheet.innerHTML,/--pair-stdin/)
  assert.doesNotMatch(sheet.innerHTML,/OFFLINE-CODE/)
  assert.equal(requests.length,1)
})

test('SSH 自动接入使用服务端提供的命令，等待终端提示再生成配对码',async()=>{
  const {run,sheet,requests}=pairingFixture()
  run(`db.join={mode:'ssh',address:'user@mac.local',command:'git clone example && example-install --ssh <target>'}`)
  assert.match(run('nodes()'),/SSH 自动接入/)
  assert.match(run('nodes()'),/自动维护隧道/)
  assert.match(run('db.nodes=[];onboarding()'),/接入新 Mac/)
  await run('pair()')
  assert.match(sheet.innerHTML,/Git 和 uv/)
  assert.match(sheet.innerHTML,/同一局域网/)
  assert.match(sheet.innerHTML,/SSH 密钥登录此主机/)
  assert.match(sheet.innerHTML,/无需手动转发/)
  assert.match(sheet.innerHTML,/连接到 user@mac\.local/)
  assert.match(sheet.innerHTML,/git clone example &amp;&amp; example-install --ssh &lt;target&gt;/)
  assert.match(sheet.innerHTML,/等终端提示后再粘贴配对码/)
  assert.doesNotMatch(sheet.innerHTML,/--pair-stdin|--fingerprint|OFFLINE-CODE/)
  assert.equal(requests.length,0)
  await run("act({dataset:{act:'generateCode'}})")
  assert.equal(requests.length,1)
  assert.match(run("$('#pairStep').innerHTML"),/OFFLINE-CODE-1/)
  assert.doesNotMatch(sheet.innerHTML,/OFFLINE-CODE/)
})
