from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,FancyArrowPatch,Circle
OUT=Path(__file__).parent
BG='#f8fafc';INK='#182b49';MUTED='#526078';BLUE='#315fe5';TEAL='#087f85';AMBER='#a96813'
plt.rcParams.update({'font.family':'DejaVu Sans','svg.fonttype':'none'})
def canvas(title,sub):
 f,a=plt.subplots(figsize=(13,8),dpi=160);f.patch.set_facecolor(BG);a.set_facecolor(BG)
 a.set_xlim(0,13);a.set_ylim(0,8);a.axis('off');f.subplots_adjust(0,0,1,1)
 a.text(.6,7.35,title,fontsize=29,fontweight='bold',color=INK)
 a.text(.6,6.82,sub,fontsize=15,color=MUTED)
 return f,a

def box(a,x,y,w,h,title,body='',color=BLUE,num=None):
 a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.02,rounding_size=.16',facecolor='white',edgecolor=color,lw=1.6,zorder=3))
 a.text(x+w/2,y+h-.3,title,ha='center',va='top',fontsize=19,fontweight='bold',color=color,zorder=4)
 if body:a.text(x+w/2,y+(h-.5)/2,body,ha='center',va='center',fontsize=15,color=INK,linespacing=1.45,zorder=4)
 if num:
  a.add_patch(Circle((x+.18,y+h-.02),.23,facecolor=color,edgecolor=BG,lw=3,zorder=5));a.text(x+.18,y+h-.02,str(num),ha='center',va='center',fontsize=13,fontweight='bold',color='white',zorder=6)
def arrow(a,p,q,label=None,color=MUTED):
 a.add_patch(FancyArrowPatch(p,q,arrowstyle='-|>',mutation_scale=18,lw=1.7,color=color,zorder=2))
 if label:a.text((p[0]+q[0])/2,(p[1]+q[1])/2+.13,label,ha='center',fontsize=13,color=color,bbox={'facecolor':BG,'edgecolor':'none','pad':3},zorder=5)
def line(a,points):a.plot([p[0] for p in points],[p[1] for p in points],color=MUTED,lw=1.7,zorder=1)
def note(a,text):a.text(.6,.38,text,fontsize=13,color=MUTED)
def save(f,n):
 for ext in ['png','svg']:f.savefig(OUT/f'{n}.{ext}',facecolor=BG,dpi=160)
 plt.close(f)

f,a=canvas('How we compare AI models','Give them the same challenges. Check their answers. Show the evidence.')
box(a,.65,4.65,3.5,1.55,'Choose the models','Record which model and\ncomputer we are testing',num=1)
box(a,4.75,4.65,3.5,1.55,'Give them tasks','Write code, investigate logs\nand solve practical problems',num=2)
box(a,8.85,4.65,3.5,1.55,'Check the answers','Run the code or compare\nthe answer with known facts',num=3)
arrow(a,(4.15,5.42),(4.75,5.42));arrow(a,(8.25,5.42),(8.85,5.42))
line(a,[(10.6,4.65),(10.6,4.15),(6.5,4.15)]);arrow(a,(6.5,4.15),(6.5,3.65))
box(a,2.55,1.6,7.9,2.05,'See what each model does well','How often is it right?  •  How fast is it?\nCan it fix mistakes?  •  Does wording change its answers?\nOpen the results to inspect the evidence.',color=TEAL,num=4)
note(a,'Scores use tests and reference answers. Computer differences are recorded.')
save(f,'friendly-01-overview')

f,a=canvas('Can it fix its own code?','We test the first answer, then see whether feedback helps.')
box(a,.65,4.65,3.5,1.55,'Ask for some code','Give the model a clear task',num=1)
box(a,4.75,4.65,3.5,1.55,'Try the code','Run it against tests\nwith known answers',num=2)
box(a,8.85,4.65,3.5,1.55,'Does it work?','The tests decide',color=TEAL,num=3)
arrow(a,(4.15,5.42),(4.75,5.42));arrow(a,(8.25,5.42),(8.85,5.42))
box(a,8.85,2.05,3.5,1.45,'Yes: record success','First try or after a fix?',color=TEAL)
arrow(a,(10.6,4.65),(10.6,3.5),'Yes')
box(a,3.5,2.05,4.55,1.45,'No: show what went wrong','Ask the model to fix its code',color=AMBER)
line(a,[(9.2,4.65),(9.2,3.85),(5.77,3.85)]);arrow(a,(5.77,3.85),(5.77,3.5),'No')
line(a,[(3.5,2.77),(2.4,2.77),(2.4,4.25),(6.5,4.25)]);arrow(a,(6.5,4.25),(6.5,4.65))
a.text(6.5,1.25,'Stop after 5 attempts: worked first time • fixed later • still broken',ha='center',fontsize=16,color=INK,fontweight='bold')
note(a,'This feedback loop is only for self-repair tests. Regular coding tests score each answer independently.')
save(f,'friendly-02-self-repair')

f,a=canvas('Can it spot trouble in a system?','We use realistic, made-up cases where the expected answer is known.')
box(a,.65,4.65,3.5,1.65,'Give it the evidence','System logs, settings\nand a timeline',num=1)
box(a,4.75,4.65,3.5,1.65,'Ask what it means','What is wrong?\nWhat should we do next?',num=2)
box(a,8.85,4.65,3.5,1.65,'Check its answer','Does it match the facts?\nDoes its advice fit the evidence?',num=3,color=TEAL)
arrow(a,(4.15,5.47),(4.75,5.47));arrow(a,(8.25,5.47),(8.85,5.47))
a.text(6.5,3.92,'A good model must handle all three situations',ha='center',fontsize=18,fontweight='bold',color=INK)
box(a,.65,1.65,3.5,1.65,'Something is wrong','Spot the problem and\nsuggest a useful next step',color=AMBER)
box(a,4.75,1.65,3.5,1.65,'Nothing is wrong','Avoid raising\na false alarm',color=TEAL)
box(a,8.85,1.65,3.5,1.65,'Evidence is missing','Say what is unknown\nand what to check next',color=BLUE)
a.text(6.5,1.0,'Includes security risks, backups, failures, recovery and changes over time.',ha='center',fontsize=15,color=INK)
note(a,'48 cases. The model sees the evidence, but never the answer key during the test.')
save(f,'friendly-03-operations')
