from desktop import run
from pathlib import Path
import tempfile,json,sys,subprocess
with tempfile.TemporaryDirectory(dir='.') as folder:
 p=Path(folder)
 for n in ['spring','focus','camera','bounce','advanced_motion','demo']:
  print(run('examples/'+n+'.json',p/(n+'.ent'),'build'))
 requests=[('entry_build_typography',dict(plan='examples/spring.json',output=str(p/'mcp.ent'))),('entry_analyze_reference',dict(project=str(p/'mcp.ent'),output=str(p/'graph.json')))]
 for name,args in requests:
  m=dict(jsonrpc='2.0',id=1,method='tools/call',params=dict(name=name,arguments=args))
  r=json.loads(subprocess.check_output([sys.executable,'mcp_server.py'],input=json.dumps(m)+'\n',text=True));print(r);assert not r['result'].get('isError')
 g=json.loads((p/'graph.json').read_text(encoding='utf8'))['insights']
 assert g['call_graph'] and g['time_hints'] and not g['unresolved']
