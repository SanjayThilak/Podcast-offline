import os,sys,time,json,traceback
import tkinter as tk
from tkinter import ttk
from pathlib import Path
from layout import claim
base=Path(sys.argv[1])
window_lock=claim(base,'dashboard')
if window_lock is None:
    sys.exit(0)
def snapshot():
 data=json.loads((base/'progress.json').read_text(encoding='utf8'))
 return dict(data,folder=base)
win=tk.Tk()
win.title('Podcast Studio   •   Live progress')
win.configure(bg='#f5f7fb')
win.geometry('510x450')
win.minsize(510,450)
style=ttk.Style()
style.theme_use('clam')
values={}
def line(key,size=11,bold=False,color='#21324c',x=24,y=0,right=False):
    values[key]=tk.StringVar()
    tk.Label(win,textvariable=values[key],font=('Segoe UI',size,'bold' if bold else 'normal'),fg=color,bg='#f5f7fb',justify='left',wraplength=458).place(x=486 if right else x,y=y,anchor='ne' if right else 'nw')
def bar(key,y,color):
    name=key+'.Horizontal.TProgressbar'
    style.configure(name,background=color,troughcolor='#dee6ef',borderwidth=0,lightcolor=color,darkcolor=color)
    values[key]=tk.DoubleVar()
    ttk.Progressbar(win,variable=values[key],style=name).place(x=26,y=y,width=458,height=14)
line('title',19,True,y=16);line('time',10,color='#536782',y=25,right=True)
line('phase',11,y=60);line('gpu',11,True,y=107);line('eta',10,y=109,right=True)
bar('pct',138,'#008974')
line('done',11,True,y=177);line('estimate',10,y=179,right=True)
bar('progress',208,'#396dc4')
line('cpu',10,y=245);line('history',9,color='#536782',y=312)
line('hint',9,color='#536782',y=418)
values['hint'].set('Updates every 2 seconds. Closing this window leaves the queue running.')
current=base
ttk.Button(win,text='Open episode folder',command=lambda:os.startfile(current)).place(x=26,y=361)
pin=tk.BooleanVar()
ttk.Checkbutton(win,text='Always on top',variable=pin,command=lambda:win.attributes('-topmost',pin.get())).place(x=340,y=366)
def update():
    global current
    try:
        data=snapshot()
        if data['phase'].startswith(('Exported |','Draft ready')):
            win.destroy()
            return
        current=data.pop('folder')
        for k,v in data.items():values[k].set(v)
        values['time'].set(time.strftime('LIVE   %H:%M:%S'))
    except Exception as e:
        values['time'].set('Refreshing…')
        if not values['title'].get():values['title'].set('Waiting for queue')
        if not isinstance(e,(FileNotFoundError,ValueError)):traceback.print_exc()
    win.after(2000,update)
update()
win.mainloop()

