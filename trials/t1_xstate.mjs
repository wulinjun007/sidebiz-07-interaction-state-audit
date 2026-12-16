// 实测：用 XState v5 + @xstate/graph 给 demo 应用建「现状」与「修复后」状态机，自动找死路/缺出口/缺超时/缺错误态
import { createMachine } from 'xstate';
import * as G from '@xstate/graph';
import { writeFileSync } from 'node:fs';
const asIs = createMachine({ id: 'signup_asis', initial: 'form', states: {
  form: { on: { SUBMIT: 'loading', OPEN_TERMS: 'modal' } },
  loading: { on: { RESOLVE: 'done' } },          // 无 REJECT / TIMEOUT
  modal: {},                                       // 无 CLOSE：死路
  done: {}                                         // 非 final 却无出口
}});
const fixed = createMachine({ id: 'signup_fixed', initial: 'form', states: {
  form: { on: { SUBMIT: 'validating', OPEN_TERMS: 'modal' } },
  validating: { on: { VALID: 'loading', INVALID: 'form' } },
  loading: { on: { RESOLVE: 'done', REJECT: 'error' }, after: { 10000: 'timeout' } },
  error: { on: { RETRY: 'loading', BACK: 'form' } },
  timeout: { on: { RETRY: 'loading', BACK: 'form' } },
  modal: { on: { CLOSE: 'form' } },
  done: { type: 'final' }
}});
function audit(m) {
  const cfg = m.config.states; const issues = [];
  for (const [k, s] of Object.entries(cfg)) {
    const outs = Object.keys(s.on || {}).concat(Object.keys(s.after || {}));
    if (!outs.length && s.type !== 'final') issues.push({ state: k, rule: 'dead_end', msg: '非终态但没有任何出口' });
    if (/loading|submit/.test(k)) {
      if (!Object.keys(s.after || {}).length && !outs.includes('TIMEOUT')) issues.push({ state: k, rule: 'no_timeout', msg: '加载态没有超时转移' });
      if (!outs.some(e => /REJECT|ERROR/.test(e))) issues.push({ state: k, rule: 'no_error', msg: '加载态没有失败/错误转移' });
    }
    if (/modal|sheet|dialog/.test(k) && !outs.some(e => /CLOSE|BACK|CANCEL/.test(e))) issues.push({ state: k, rule: 'no_back', msg: '浮层没有关闭/返回' });
  }
  if (!Object.keys(cfg).some(k => /error/.test(k))) issues.push({ state: '*', rule: 'no_error_state', msg: '整个流程没有错误态' });
  return issues;
}
const out = {};
for (const m of [asIs, fixed]) {
  const sp = G.getShortestPaths(m);
  const simple = G.getSimplePaths(m);
  out[m.id] = { states: Object.keys(m.config.states).length, shortest_paths: sp.length, simple_paths: simple.length,
    reachable: [...new Set(sp.map(p => JSON.stringify(p.state.value)))].length, issues: audit(m) };
}
out.graph_exports = Object.keys(G).filter(k => /Path|Graph|TestModel|adjacency/i.test(k));
writeFileSync(new URL('./t1_out.json', import.meta.url), JSON.stringify(out, null, 1));
console.log(JSON.stringify(out, null, 1));
