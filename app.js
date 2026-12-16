(function(){
var IMG=window.IMG||{};
document.querySelectorAll('img[data-img]').forEach(function(im){var k=im.getAttribute('data-img');im.src=IMG[k]||({hero:'assets/hero-diagnosis.jpg',desk:'assets/walkthrough-desk-sm.jpg',cards:'assets/state-cards-sm.jpg'})[k];});
var P=window.D7.presets, cur=Object.keys(P)[0], off={};
var ta=document.getElementById('dsl');
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function kind(n,finals){if(finals[n])return 'final';if(/error|fail|timeout/i.test(n))return 'error';if(/loading|ing$|submit|fetch|auth/i.test(n))return 'loading';if(/modal|dialog|sheet|drawer|popup/i.test(n))return 'modal';return 'view';}
function parse(txt){var m={initial:null,finals:{},edges:[],states:[]},seen={};
 txt.split(/\n/).forEach(function(l,i){l=l.trim();if(!l||l[0]==='#')return;var a;
  if((a=l.match(/^@initial\s+(\S+)/))){m.initial=a[1];add(a[1]);return;}
  if((a=l.match(/^@final\s+(\S+)/))){m.finals[a[1]]=1;add(a[1]);return;}
  if((a=l.match(/^(\S+)\s+-([A-Za-z0-9_]+)->\s*(\S+)$/))){m.edges.push({from:a[1],ev:a[2],to:a[3],line:l});add(a[1]);add(a[3]);}});
 function add(s){if(!seen[s]){seen[s]=1;m.states.push(s);}}
 if(!m.initial)m.initial=m.states[0];return m;}
function base(s){var b=s.replace(/_?loading$/i,'');return b&&b!==s?b:s;}
function audit(m){var out={},iss=[];m.states.forEach(function(s){out[s]=[];});
 m.edges.forEach(function(e){if(!off[cur+'|'+e.line])out[e.from].push(e);});
 var reach={},q=[m.initial];reach[m.initial]=1;while(q.length){var s=q.shift();(out[s]||[]).forEach(function(e){if(!reach[e.to]){reach[e.to]=1;q.push(e.to);}});}
 var hasErr=m.states.some(function(s){return kind(s,m.finals)==='error'&&reach[s];});
 m.states.forEach(function(s){var k=kind(s,m.finals),o=out[s],evs=o.map(function(e){return e.ev;}).join(' ');
  if(!reach[s])iss.push({sev:'P2',dim:'任务流程',state:s,rule:'unreachable',msg:'从起点到不了这个状态',fix:null});
  if(k!=='final'&&k!=='modal'&&!o.length)iss.push({sev:k==='modal'?'P1':'P1',dim:'任务流程',state:s,rule:'dead_end',msg:'非终态没有任何出口（死路）',fix:k==='view'&&/done|sent|success|result/i.test(s)?'@final '+s:s+' -BACK-> '+m.initial});
  if(k==='loading'){if(!/TIMEOUT/.test(evs))iss.push({sev:'P0',dim:'异常与边界',state:s,rule:'no_timeout',msg:'加载态没有超时转移，网络挂起时用户会一直等',fix:s+' -TIMEOUT-> '+base(s)+'_timeout'});
   if(!/FAIL|ERROR|REJECT/.test(evs))iss.push({sev:'P0',dim:'状态覆盖',state:s,rule:'no_error',msg:'加载态没有失败转移，接口报错时停在加载',fix:s+' -FAIL-> '+base(s)+'_error'});}
  if(k==='modal'&&!/CLOSE|BACK|CANCEL|RESUME/.test(evs))iss.push({sev:'P1',dim:'反馈与控制',state:s,rule:'no_back',msg:'浮层没有关闭/返回',fix:s+' -CLOSE-> '+(m.edges.filter(function(e){return e.to===s;})[0]||{from:m.initial}).from});
  if(k==='error'&&!/RETRY|BACK/.test(evs))iss.push({sev:'P1',dim:'异常与边界',state:s,rule:'error_no_recovery',msg:'错误态没有重试或返回',fix:s+' -RETRY-> '+m.initial});});
 if(!hasErr)iss.push({sev:'P1',dim:'状态覆盖',state:'*',rule:'no_error_state',msg:'整个流程没有可到达的错误态',fix:null});
 return {iss:iss,out:out,reach:reach};}
var DIMS=['任务流程','状态覆盖','异常与边界','反馈与控制'];
function run(){var m=parse(ta.value),r=audit(m),iss=r.iss;
 var pen={P0:15,P1:8,P2:3},score=Math.max(0,100-iss.reduce(function(s,x){return s+pen[x.sev];},0));
 var el=document.getElementById('score');el.textContent=score;el.className='big'+(score>=85?' good':score>=60?' mid':'');
 var c={P0:0,P1:0,P2:0};iss.forEach(function(x){c[x.sev]++;});
 document.getElementById('scoreTxt').textContent=m.states.length+' 个状态 · '+m.edges.length+' 条转移 · P0×'+c.P0+' P1×'+c.P1+' P2×'+c.P2;
 document.getElementById('dims').innerHTML=DIMS.map(function(d){var p=iss.filter(function(x){return x.dim===d;}).reduce(function(s,x){return s+pen[x.sev];},0);var v=Math.max(0,100-p*2);return '<span>'+d+'</span><i><b style="width:'+v+'%"></b></i><span class="mono">'+v+'</span>';}).join('');
 var ul=document.getElementById('edges');ul.innerHTML='';m.edges.forEach(function(e){var k=cur+'|'+e.line,li=document.createElement('li');li.className=off[k]?'off':'';li.innerHTML='<input type="checkbox" '+(off[k]?'':'checked')+' aria-label="'+esc(e.line)+'"><span>'+esc(e.from)+' —'+esc(e.ev)+'→ '+esc(e.to)+'</span>';li.querySelector('input').onchange=function(ev){off[k]=!ev.target.checked;run();};ul.appendChild(li);});
 var ol=document.getElementById('issues');ol.innerHTML=iss.length?'':'<li>没有检出问题。所有非终态都有出口，加载态有超时和失败分支。</li>';
 iss.forEach(function(x){var li=document.createElement('li');li.innerHTML='<span class="sev '+x.sev+'">'+x.sev+'</span><b class="mono">'+esc(x.state)+'</b> '+esc(x.msg)+(x.fix?' <button type="button">补上：'+esc(x.fix)+'</button>':'');if(x.fix)li.querySelector('button').onclick=function(){ta.value=ta.value.replace(/\s*$/,'')+'\n'+x.fix;run();};ol.appendChild(li);});
 graph(m,r);window.__last={m:m,iss:iss,score:score};}
function graph(m,r){var depth={},q=[m.initial];depth[m.initial]=0;while(q.length){var s=q.shift();(r.out[s]||[]).forEach(function(e){if(depth[e.to]==null){depth[e.to]=depth[s]+1;q.push(e.to);}});}
 var maxd=0;m.states.forEach(function(s){if(depth[s]==null)depth[s]=-1;maxd=Math.max(maxd,depth[s]);});
 var cols={},pos={};m.states.forEach(function(s){var d=depth[s]<0?maxd+1:depth[s];(cols[d]=cols[d]||[]).push(s);});
 var nc=Object.keys(cols).length,W=Math.max(420,nc*110),Hh=Math.max(140,Math.max.apply(null,Object.keys(cols).map(function(k){return cols[k].length;}))*44+20);
 Object.keys(cols).forEach(function(d,ci){cols[d].forEach(function(s,i){pos[s]={x:14+ci*110,y:12+i*44};});});
 var bad={};r.iss.forEach(function(x){bad[x.state]=x.sev==='P0'?2:Math.max(bad[x.state]||0,1);});
 var o='<svg viewBox="0 0 '+W+' '+Hh+'" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="状态图" font-family="JetBrains Mono,monospace" font-size="10">';
 m.edges.forEach(function(e){if(off[cur+'|'+e.line])return;var a=pos[e.from],b=pos[e.to];o+='<line x1="'+(a.x+90)+'" y1="'+(a.y+14)+'" x2="'+b.x+'" y2="'+(b.y+14)+'" stroke="#3d5a73" stroke-width="1.2"/>';});
 m.states.forEach(function(s){var p=pos[s],f=bad[s]===2?'#b42318':bad[s]===1?'#f2e64b':'#f5f8f5',tc=bad[s]===2?'#fff':'#1f2d3d',fin=m.finals[s];
  o+='<rect x="'+p.x+'" y="'+p.y+'" width="90" height="28" rx="'+(fin?14:2)+'" fill="'+f+'" stroke="#1f2d3d" stroke-width="'+(s===m.initial?2.4:1.2)+'"/><text x="'+(p.x+45)+'" y="'+(p.y+18)+'" text-anchor="middle" fill="'+tc+'">'+esc(s.length>13?s.slice(0,12)+'…':s)+'</text>';});
 document.getElementById('graph').innerHTML=o+'</svg>';}
function tabs(){var t=document.getElementById('presetTabs');t.innerHTML='';Object.keys(P).forEach(function(k){var b=document.createElement('button');b.textContent=P[k].label;b.className=k===cur?'on':'';b.onclick=function(){cur=k;ta.value=P[k].dsl;tabs();run();};t.appendChild(b);});}
ta.value=P[cur].dsl;ta.addEventListener('input',function(){clearTimeout(ta._t);ta._t=setTimeout(run,250);});tabs();run();
document.getElementById('dl').onclick=function(){var L=window.__last,lines=['# 状态机体检单','','- 流程：'+P[cur].label,'- 分数：'+L.score+' / 100','- 状态数：'+L.m.states.length+'，转移数：'+L.m.edges.length,'','## 问题与修复',''];
 if(!L.iss.length)lines.push('未检出问题。');L.iss.forEach(function(x,i){lines.push((i+1)+'. ['+x.sev+'] '+x.state+'：'+x.msg+(x.fix?'  \n   修复建议：'+x.fix:''));});
 lines.push('','## 当前状态与转移','','text',ta.value,'','> 规则：死路、加载无超时、加载无失败、浮层无返回、错误态无恢复、无错误态、不可达。分数＝100−15×P0−8×P1−3×P2。由方向 07 体检台生成，需人工复核。');
 var md=lines.join('\n').replace('\ntext\n','\n'+String.fromCharCode(96,96,96)+'text\n')+'';md=md.replace(ta.value+'\n\n>',ta.value+'\n'+String.fromCharCode(96,96,96)+'\n\n>');
 var a=document.createElement('a');a.href=URL.createObjectURL(new Blob([md],{type:'text/markdown;charset=utf-8'}));a.download='state-audit-'+cur+'.md';a.click();setTimeout(function(){URL.revokeObjectURL(a.href);},1000);};
var PATHS={n:['in','parse','gen','val','gate','out'],t:['in','parse','gen','local','val','gate','out'],r:['in','parse','gen','val','gate','regen','val','gate','out']};
var NOTE={n:'正常执行：Playwright 按页面清单采集截图并注入异常 → 远程视觉模型写初判 → 状态机规则检查 → 顾问复核 → 输出体检单与修复清单。',
 t:'模型超时：远程视觉模型无响应时切到本地 VL 模型继续判读；规则检查不依赖模型，结论不受影响。',
 r:'人工退回：顾问认为 P3 页的判读不对，只重判 P3，其余页结论保留（机制同方向 06 的 LangGraph interrupt 实测）。'};
var svg=document.querySelector('.branch-svg'),bc='n',timer=null;
function lit(b,upto){var p=PATHS[b],n=upto==null?p.length:upto;
 svg.querySelectorAll('.e').forEach(function(e){e.setAttribute('class',e.getAttribute('class').replace(/ lit-\w/g,''));});
 svg.querySelectorAll('.nd').forEach(function(g){g.setAttribute('class','nd');});
 for(var i=0;i<n;i++){var g=svg.querySelector('.nd[data-n="'+p[i]+'"]');if(g)g.setAttribute('class','nd lit'+((p[i]==='local'||p[i]==='regen')?' warn':'')+(i===n-1&&upto!=null?' cur':''));
  if(i>0){var e=svg.querySelector('.e[data-a="'+p[i-1]+'"][data-b="'+p[i]+'"]');if(e)e.setAttribute('class',e.getAttribute('class')+' lit-'+b);}}
 document.getElementById('branchNote').textContent=NOTE[b];}
document.querySelectorAll('#branch .tabs button[data-b]').forEach(function(btn){btn.onclick=function(){clearInterval(timer);bc=btn.getAttribute('data-b');document.querySelectorAll('#branch .tabs button[data-b]').forEach(function(x){x.className=x===btn?'on':'';});lit(bc);};});
document.getElementById('stepBtn').onclick=function(){clearInterval(timer);var k=1;lit(bc,k);timer=setInterval(function(){k++;if(k>PATHS[bc].length){clearInterval(timer);lit(bc);return;}lit(bc,k);},700);};
lit('n');
})();
