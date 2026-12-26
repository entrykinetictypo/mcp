from pathlib import Path
import json
from harness import build
from reference import analyze

def run(src,out,mode):
    if Path(out).exists():raise FileExistsError('기존 파일 보호를 위해 새 이름을 선택하세요.')
    if mode=='build':return build(src,out)
    data=analyze(src)
    with open(out,'x',encoding='utf8') as f:json.dump(data,f,indent=2,ensure_ascii=False)
    return {k:data[k] for k in ('objects','functions','blocks')}

if __name__=='__main__':
    import tkinter as tk
    from tkinter import filedialog as fd,messagebox as msg,ttk
    root=tk.Tk();root.title('Entry Typography 0.7');root.resizable(False,False)
    def select(mode):
        src=Path(__file__).parent/'examples/focus.json' if mode=='demo' else fd.askopenfilename(filetypes=[('Entry','*.json *.ent' if mode=='analyze' else '*.json')])
        if not src:return
        ext='.json' if mode=='analyze' else '.ent'
        out=fd.asksaveasfilename(initialfile=Path(src).stem+('_report' if mode=='analyze' else '_new')+ext,defaultextension=ext)
        if not out:return
        try:
            r=run(src,out,'analyze' if mode=='analyze' else 'build')
            msg.showinfo('완료',f"{out}\n오브젝트 {r['objects']}개 · 함수 {r['functions']}개 · 블록 {r['blocks']}개")
        except Exception as e:msg.showerror('파일 확인',str(e))
    panel=ttk.Frame(root,padding=24);panel.pack()
    ttk.Label(panel,text='엔트리 타이포그래피',font=('Malgun Gothic',16,'bold')).pack(anchor='w',pady=8)
    for mode,label in [('demo','추적·자동 구도 예제 만들기'),('build','모션 계획 JSON → 엔트리 작품'),('analyze','작품 ENT / project.json → 분석 보고서')]:
        ttk.Button(panel,text=label,width=42,command=lambda m=mode:select(m)).pack(fill='x',ipady=7,pady=4)
    root.mainloop()
