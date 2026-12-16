from .core import Task


def c_tasks():
    head = """#include <stddef.h>
#include <stdio.h>
#include <limits.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include <pthread.h>
"""

    def case(name, sig, desc, body, test, tier="Expert", prefix="", setup=""):
        return Task(
            "c",
            name,
            "Implement in C11 without main. Include all necessary headers and the exact types below. Return only code.\n"
            + prefix
            + sig
            + ";\n"
            + desc,
            head + prefix + sig + "{" + body + "}",
            {
                "test": head
                + prefix
                + sig
                + ";\n"
                + setup
                + "\nint main(void){"
                + test
                + 'puts("PASS");return 0;}'
            },
            tier,
        )

    yield case(
        "saturating_add",
        "int sat(int a,int b)",
        "Add, clamping to INT_MIN or INT_MAX without signed overflow.",
        "long long v=(long long)a+b;return v>INT_MAX?INT_MAX:v<INT_MIN?INT_MIN:v;",
        "assert(sat(INT_MAX,2)==INT_MAX && sat(INT_MIN,-1)==INT_MIN);assert(sat(INT_MIN,INT_MAX)==-1 && sat(5,-3)==2);",
        "Standard",
    )
    yield case(
        "frame_length",
        "int frame(const unsigned char *p,size_t n)",
        "Read a two-byte big-endian payload length. Return total frame bytes including header, 0 if incomplete, -1 if length exceeds 4096 even when incomplete. Ignore later bytes.",
        "if(n<2)return 0;int k=p[0]*256+p[1];return k>4096?-1:n<k+2?0:k+2;",
        "unsigned char x[4100]={0,2}; assert(!frame(NULL,0)&&!frame(x,1)&&!frame(x,3)&&frame(x,8)==4);x[0]=16;assert(frame(x,2)==-1);x[1]=0;assert(frame(x,4098)==4098);x[0]=0;assert(frame(x,2)==2);",
        "Advanced",
    )
    yield case(
        "allocation_failure",
        "int grow(int **p,size_t count,void *(*resize)(void *,size_t))",
        "Grow an int array using only the supplied resize callback. Return -1 on zero count, size overflow or failure and preserve the pointer. Return 0 and publish the new pointer on success.",
        "if(!count||count>SIZE_MAX/sizeof(int))return -1;void *q=resize(*p,count*sizeof(int));if(!q)return -1;*p=q;return 0;",
        "int *p=old;assert(grow(&p,0,cb)==-1&&grow(&p,SIZE_MAX,cb)==-1&&!calls);assert(grow(&p,3,cb)==-1&&p==old);assert(!grow(&p,3,cb)&&p==next&&calls==2);",
        setup="static int old[1],next[3],calls; void *cb(void *p,size_t n){assert(p==old&&n==3*sizeof(int));return ++calls==1?NULL:next;}",
    )
    yield case(
        "stream_csv",
        "size_t rows(int *quoted,const char *p,size_t n)",
        "Count LF record terminators outside quotes in this chunk of valid CSV. State initially 0. Toggle *quoted (0/1) on every double quote, including both halves of a doubled quote, preserving state across chunks. No allocations.",
        """size_t k=0;for(size_t i=0;i<n;i++){if(p[i]=='"')*quoted=!*quoted;else if(p[i]=='\\n'&&!*quoted)k++;}return k;""",
        r"""char *s="a,\"b\nc\"\"d\"\r\nx,y\n";for(size_t j=0;j<=strlen(s);j++){int q=0;size_t k=rows(&q,s,j);k+=rows(&q,s+j,strlen(s)-j);assert(!q&&k==2);}int q=0;assert(!rows(&q,"\"",1)&&q==1);""",
    )
    yield case(
        "window_sum",
        "long long peak(const int *p,size_t n,size_t k)",
        "Maximum sum of exactly k adjacent elements. 1 <= k <= n <= 200000. Linear time and constant extra space.",
        "long long s=0,b=LLONG_MIN;for(size_t i=0;i<n;i++){s+=p[i];if(i>=k)s-=p[i-k];if(i+1>=k&&s>b)b=s;}return b;",
        "int a[]={-4,-2,-3,0,-8};assert(peak(a,5,2)==-3&&peak(a,5,5)==-17);static int b[200000];for(int i=0;i<200000;i++)b[i]=INT_MAX;assert(peak(b,200000,100000)==100000LL*INT_MAX);",
    )
    yield case(
        "overlap_copy",
        "void move_bytes(unsigned char *dst,const unsigned char *src,size_t n)",
        "Implement memmove semantics for two ranges in the same buffer, without library copying functions or allocation.",
        "if(dst<src){for(size_t i=0;i<n;i++)dst[i]=src[i];}else while(n){--n;dst[n]=src[n];}",
        'for(int i=0;i<8;i++)for(int j=0;j<8;j++){unsigned char a[]="abcdefghijklmnop",b[17];memcpy(b,a,17);memmove(a+i,a+j,8);move_bytes(b+i,b+j,8);assert(!memcmp(a,b,17));}',
        "Advanced",
    )
    yield case(
        "varint_decode",
        "int decode(const uint8_t *p,size_t n,uint32_t *out)",
        "Decode one canonical unsigned LEB128 uint32. Return bytes consumed, 0 if incomplete, -1 for overflow, overlong or invalid fifth byte. Only modify out on success.",
        "uint32_t x=0;for(size_t i=0;i<n;i++){if(i==4&&p[i]>15)return -1;x|=(uint32_t)(p[i]&127)<<(i*7);if(p[i]<128){if(i&&!p[i])return -1;*out=x;return i+1;}}return 0;",
        "uint32_t o=8;uint8_t a[]={172,2},b[]={128,0},c[]={255,255,255,255,16};assert(!decode(a,1,&o)&&o==8);assert(decode(b,2,&o)==-1&&decode(c,5,&o)==-1&&o==8);assert(decode(a,2,&o)==2&&o==300);c[4]=15;assert(decode(c,5,&o)==5&&o==UINT32_MAX);",
        "Extreme",
    )
    yield case(
        "merge_sorted",
        "void merge(int *a,size_t n,const int *b,size_t m)",
        "Merge nondecreasing arrays into a, whose capacity is n+m. Preserve duplicates, use constant extra space and linear time. Arrays do not overlap.",
        "while(m){size_t i=n+m-1;if(n&&a[n-1]>b[m-1])a[i]=a[--n];else a[i]=b[--m];}",
        "int a[8]={-1,3,5},b[]={-2,3,4,7},w[]={-2,-1,3,3,4,5,7};merge(a,3,b,4);assert(!memcmp(a,w,sizeof w));merge(a,0,b,4);merge(a,4,b,0);assert(!memcmp(a,b,sizeof b));",
        "Advanced",
    )
    yield case(
        "producer_queue",
        "void transfer(Queue *q,int *value,int put)",
        "Implement a blocking FIFO using the initialized pthread mutex and condition variable. put=1 enqueues *value, put=0 dequeues into *value. Capacity 8. head is the index of the next item to read. Handle spurious wakeups and concurrent producers/consumers.",
        "pthread_mutex_lock(&q->m);while(put?q->n==8:q->n==0)pthread_cond_wait(&q->cv,&q->m);if(put){q->a[(q->head+q->n)%8]=*value;q->n++;}else{*value=q->a[q->head];q->head=(q->head+1)%8;q->n--;}pthread_cond_broadcast(&q->cv);pthread_mutex_unlock(&q->m);",
        "pthread_t p;assert(!pthread_create(&p,NULL,produce,NULL));for(int i=0;i<3000;i++){int x=-1;transfer(&q,&x,0);assert(x==i);}pthread_join(p,NULL);assert(!q.n);",
        "Extreme",
        "typedef struct {pthread_mutex_t m; pthread_cond_t cv; int a[8],head,n;} Queue;\n",
        "Queue q={PTHREAD_MUTEX_INITIALIZER,PTHREAD_COND_INITIALIZER,{0},0,0};void *produce(void *arg){for(int i=0;i<3000;i++){int x=i;transfer(&q,&x,1);}return NULL;}",
    )


def python_tasks():
    def case(name, desc, body, test, tier="Expert"):
        return Task(
            "python",
            name,
            "Implement in Python 3 using only the standard library. Return code only. "
            + desc,
            body,
            {"test": "from solution import solve\n" + test + '\nprint("PASS")'},
            tier,
        )

    yield case(
        "merge_streams",
        "solve(streams) lazily merges sorted iterators of (timestamp, text) by timestamp, breaking ties by stream order. Preserve duplicates and support unbounded streams.",
        "import heapq\ndef solve(streams):return heapq.merge(*streams,key=lambda x:x[0])",
        """import itertools as it
a=iter([(1,'z'),(4,'c')]);b=iter([(1,'a'),(4,'b')])
assert list(solve([a,b]))==[(1,'z'),(1,'a'),(4,'c'),(4,'b')]
assert list(it.islice(solve([((i,'x') for i in it.count())]),3))==[(0,'x'),(1,'x'),(2,'x')]""",
    )
    yield case(
        "persistent_jobs",
        "solve(path,now,jobs) persists new (id,due) integer jobs to a SQLite file. First submission wins, even after delivery. Atomically mark and return all due, undelivered IDs ordered by due then ID. Multiple processes may call concurrently.",
        """import sqlite3
def solve(path,now,jobs):
 c=sqlite3.connect(path)
 try:
  with c:
   c.execute('BEGIN IMMEDIATE')
   c.execute('create table if not exists jobs(id integer primary key,due integer,done default 0)')
   c.executemany('insert or ignore into jobs(id,due) values(?,?)',jobs)
   ids=[r[0] for r in c.execute('select id from jobs where due<=? and done=0 order by due,id',(now,))]
   c.execute('update jobs set done=1 where due<=?',(now,))
   return ids
 finally:c.close()""",
        """assert solve('jobs.db',1,[(2,4),(1,4),(5,1)])==[5]
assert solve('jobs.db',2,[(5,1),(2,2)])==[]
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(2) as pool: assert sorted(pool.map(lambda _:solve('jobs.db',4,[]),range(2)))==[[],[1,2]]
assert solve('jobs.db',99,[(5,2)])==[]""",
        "Extreme",
    )
    yield case(
        "bounded_file",
        "solve(path) sums one signed integer per nonblank text line, skipping malformed lines. Stay below 2 MiB peak traced Python allocations on a 6 MiB file.",
        """def solve(path):
 s=0
 with open(path) as f:
  for line in f:
   try:s+=int(line)
   except ValueError:pass
 return s""",
        """import tracemalloc
with open('log','w') as f:
 for _ in range(700):f.write('12\\n-5\\nxx\\n\\n'*1000)
tracemalloc.start()
assert solve('log')==4900000
assert tracemalloc.get_traced_memory()[1]<2097152""",
    )
    yield case(
        "event_watermark",
        "solve(events,lag) accepts unordered integer timestamps. After each arrival emit buffered values <= max_seen-lag in ascending order. Discard arrivals strictly below the previous watermark. Flush at end. Return (list emitted, count discarded).",
        """import heapq
def solve(events,lag):
 q=[];out=[];lost=0;mark=float('-inf')
 for t in events:
  if t<mark:lost+=1;continue
  heapq.heappush(q,t);mark=max(mark,t-lag)
  while q and q[0]<=mark:out.append(heapq.heappop(q))
 return out+sorted(q),lost""",
        "assert solve([10,8,13,9,10,12],3)==([8,10,10,12,13],1)\nassert solve([],0)==([],0)",
    )
    yield case(
        "json_lines",
        "solve(chunks) consumes arbitrary UTF-8 byte chunks with LF-delimited JSON records. Return a list of (1-based line, parsed object) pairs. Skip invalid JSON and invalid UTF-8 lines. Include final unterminated record.",
        """import json
def solve(chunks):
 out=[]
 for i,b in enumerate(b''.join(chunks).split(b'\\n'),1):
  try:out.append((i,json.loads(b.decode())))
  except ValueError:pass
 return out""",
        """assert solve([b'"\\xc3',b'\\xa9"\\n{',b'}\\n\\xff\\nnull'])==[(1,'é'),(2,{}),(4,None)]
assert solve([b'\\nBAD\\n1'])==[(3,1)]""",
    )
    yield case(
        "rolling_percentile",
        "solve(nums,k) returns nearest-rank p95 for every complete sliding window of width k, preserving duplicates. k is positive.",
        """import math
def solve(nums,k):return [sorted(nums[i:i+k])[math.ceil(.95*k)-1] for i in range(len(nums)-k+1)]""",
        "assert solve(list(range(25)),20)==list(range(18,24))\nassert solve([4,4,1],2)==[4,4]\nassert solve([],1)==[]",
        "Advanced",
    )
    yield case(
        "retry_budget",
        "solve(delays,budget) returns the list of absolute attempt times starting at 0, then adding each nonnegative delay. Stop before exceeding the inclusive budget. Never consume the remaining iterator after that.",
        """def solve(delays,budget):
 a=[0]
 for n in delays:
  if a[-1]+n>budget:break
  a.append(a[-1]+n)
 return a""",
        """def g():
 yield from [1,0,3,1]
 raise AssertionError
assert solve(g(),4)==[0,1,1,4]
assert solve([],0)==[0]""",
        "Advanced",
    )
    yield case(
        "join_versions",
        "solve(changes,queries) receives unordered (key,time,value) records and ordered (key,time) queries. Return latest value at or before each query, or None. Last input wins on equal timestamps.",
        """def solve(changes,queries):
 d={}
 for k,t,v in changes:d.setdefault(k,{})[t]=v
 return [d.get(k,{}).get(max((s for s in d.get(k,{}) if s<=t),default=None)) for k,t in queries]""",
        """assert solve([('x',3,'b'),('x',1,'a'),('x',3,'c')],[('x',3),('x',2),('x',0),('y',3)])==['c','a',None,None]""",
    )
    yield case(
        "dependency_layers",
        "solve(deps) maps a dict of job to prerequisites into a list of alphabetically sorted parallel batches, always taking all available jobs. Include implicit nodes. Raise ValueError on cycles.",
        """def solve(deps):
 left={k:set(v) for k,v in deps.items()}
 for v in deps.values():
  for k in v:left.setdefault(k,set())
 out=[]
 while left:
  batch=sorted(k for k,v in left.items() if not v)
  if not batch:raise ValueError
  out.append(batch)
  for k in batch:del left[k]
  for v in left.values():v.difference_update(batch)
 return out""",
        """assert solve({'b':['x'],'a':[],'c':['a','b']})==[['a','x'],['b'],['c']]
try:solve({'a':['b'],'b':['a']})
except ValueError:pass
else:raise AssertionError""",
    )
    yield from more_python(case)


def more_python(case):
    specs = [
        (
            "rate_limit",
            "solve(events,limit,window) returns booleans for time-ordered (time,user) requests. Admit when fewer than limit prior admissions for that user fall in (time-window,time]. Rejections consume no quota.",
            """def solve(events,limit,window):
 d={};out=[]
 for t,k in events:
  q=d[k]=[x for x in d.get(k,[]) if x>t-window]
  out.append(len(q)<limit)
  if out[-1]:q.append(t)
 return out""",
            "assert solve([(0,'a'),(0,'a'),(1,'a'),(1,'b'),(5,'a'),(5,'a')],2,5)==[True,True,False,True,True,True]",
        ),
        (
            "gap_detection",
            "solve(ranges,start,end) returns sorted disjoint uncovered half-open intervals as tuples inside [start,end), clipping unsorted overlapping input pairs.",
            """def solve(ranges,start,end):
 out=[]
 for a,b in sorted(ranges):
  if a>start and start<end:out.append((start,min(a,end)))
  start=max(start,b)
 if start<end:out.append((start,end))
 return out""",
            "assert solve([(5,9),(-3,2),(4,7),(10,15)],0,12)==[(2,4),(9,10)]\nassert solve([],1,3)==[(1,3)]",
        ),
        (
            "weighted_route",
            "solve(edges,start,end) returns the minimum total cost in a directed graph of (from,to,nonnegative cost) tuples, or None if unreachable. Allow cycles and parallel edges.",
            """import heapq
def solve(edges,start,end):
 q=[(0,start)];done=set()
 while q:
  n,u=heapq.heappop(q)
  if u==end:return n
  if u in done:continue
  done.add(u)
  for a,b,w in edges:
   if a==u:heapq.heappush(q,(n+w,b))""",
            "assert solve([(0,1,10),(1,0,0),(0,2,2),(2,1,1),(0,2,4)],0,1)==3\nassert solve([],0,1) is None and solve([],1,1)==0",
        ),
        (
            "decimal_ledger",
            "solve(entries) takes (account, decimal string) tuples. Round each posting to cents with ties to even, sum per account and return a dict of integer cents.",
            """from decimal import Decimal,ROUND_HALF_EVEN
def solve(entries):
 d={}
 for k,v in entries:d[k]=d.get(k,0)+int((Decimal(v)*100).quantize(Decimal(1),rounding=ROUND_HALF_EVEN))
 return d""",
            "assert solve([('a','0.005'),('a','1.015'),('b','-2.025')])=={'a':102,'b':-202}\nassert solve([])=={}",
        ),
        (
            "metric_resets",
            "solve(readings) takes strictly increasing (seconds,counter) pairs. Sum nonnegative deltas, treating a decrease as a reset to zero then growth. Divide by elapsed seconds. Return None with fewer than two readings.",
            """def solve(readings):
 if len(readings)>1:return sum(b-a if b>=a else b for (_,a),(_,b) in zip(readings,readings[1:]))/(readings[-1][0]-readings[0][0])""",
            "assert solve([(0,8),(2,13),(7,3),(10,5)])==1 and solve([(0,3)]) is None",
        ),
        (
            "stable_chunks",
            "solve(rows,budget) splits a list of strings into greedy nonempty lists with total UTF-8 byte size at most budget. No separators. Raise ValueError for an oversized row.",
            """def solve(rows,budget):
 out=[];n=0
 for s in rows:
  k=len(s.encode())
  if k>budget:raise ValueError
  if not out or n+k>budget:out.append([]);n=0
  out[-1].append(s);n+=k
 return out""",
            """assert solve(['é','a','ab',''],3)==[['é','a'],['ab','']]
assert solve([],3)==[]
try:solve(['é'],1)
except ValueError:pass
else:raise AssertionError""",
        ),
        (
            "nested_overlay",
            "solve(base,patch) merges dictionaries recursively, deleting keys with null patch values. Replace lists entirely. Return a deep independent result. Neither input may change.",
            """import copy
def solve(base,patch):
 out=copy.deepcopy(base) if isinstance(base,dict) else {}
 for k,v in patch.items():
  if v is None:out.pop(k,None)
  else:out[k]=solve(out.get(k),v) if isinstance(v,dict) else copy.deepcopy(v)
 return out""",
            """a={'x':{'z':4,'y':[3]},'t':1};b={'x':{'z':None},'t':{'a':[1]}}
r=solve(a,b);assert r=={'x':{'y':[3]},'t':{'a':[1]}}
r['x']['y'].clear();r['t']['a'].clear();assert a['x']['y']==[3] and b['t']['a']==[1]""",
        ),
        (
            "async_pool",
            "async solve(fns,limit) runs zero-argument async callables with at most limit active. Fill available slots. Return results in input order with exceptions replaced by their class names.",
            """import asyncio
async def solve(fns,limit):
 sem=asyncio.Semaphore(limit)
 async def call(f):
  async with sem:
   try:return await f()
   except Exception as e:return type(e).__name__
 return await asyncio.gather(*(call(f) for f in fns))""",
            """import asyncio
active=peak=0
async def work(i):
 global active,peak
 active+=1;peak=max(peak,active)
 await asyncio.sleep(.002*(4-i));active-=1
 if i==2:raise LookupError
 return i
assert asyncio.run(solve([lambda i=i:work(i) for i in range(4)],2))==[0,1,'LookupError',3] and peak==2""",
        ),
    ]
    for name, desc, body, test in specs:
        yield case(
            name, desc, body, test, "Extreme" if name == "async_pool" else "Advanced"
        )


def shell_tasks(shell):
    specs = [
        (
            "config_update",
            "set_port FILE PORT replaces all port= lines with a single final port=PORT line. Preserve other lines and their order. For invalid ports outside 1..65535 or non-digits, fail without changing input. Install via a temporary file in the same directory and rename.",
            """set_port(){ case "$2" in *[!0-9]*|'') return 1;; esac; [ "$2" -ge 1 ] && [ "$2" -le 65535 ] || return 1; local f; f=$(mktemp "$1.XXXXXX") || return 1; awk '!/^port=/' "$1" > "$f" && echo "port=$2" >> "$f" && mv "$f" "$1"; }""",
            """printf 'port=1\\nx=y\\nport=3\\n' > cfg; cp cfg prev; ! set_port cfg 70000 && cmp cfg prev && set_port cfg 80 && set_port cfg 80 && [ "$(cat cfg)" = "$(printf 'x=y\\nport=80')" ]""",
        ),
        (
            "rollback",
            "install_checked OLD NEW VALIDATOR installs NEW over OLD, runs VALIDATOR OLD and restores original on failure. Return nonzero on failed validation. Keep NEW unchanged.",
            """install_checked(){ cp "$1" "$1.bak" && cp "$2" "$1" || return 1; if "$3" "$1"; then rm "$1.bak"; else mv "$1.bak" "$1";return 1;fi; }""",
            """echo old > a; echo new > b; check(){ grep -q new "$1"; }; ! install_checked a b false && [ "$(cat a)" = old ] && install_checked a b check && [ "$(cat a)" = new ] && [ "$(cat b)" = new ]""",
        ),
        (
            "rotated_errors",
            "errors FILE... prints total lines starting ERROR across plain files and .gz files. gzip is installed.",
            """errors(){ for f in "$@";do case "$f" in *.gz) gzip -dc "$f";; *) cat "$f";; esac; done | awk '/^ERROR/{n++}END{print n+0}'; }""",
            """printf 'ERROR a\\nINFO ERROR\\n' > 'x y'; gzip -c 'x y' > x.gz; [ "$(errors x.gz 'x y')" = 2 ] && [ "$(errors /dev/null)" = 0 ]""",
        ),
        (
            "last_setting",
            "effective KEY FILE... prints last matching KEY=value across files. Preserve embedded equals signs. Skip comments. Return 1 when missing.",
            """effective(){ local k=$1;shift;awk -v k="$k" 'index($0,k"=")==1{v=substr($0,length(k)+2);seen=1}END{if(seen)print v;else exit 1}' "$@"; }""",
            """printf 'a=1\\n' > a; printf '#a=no\\na=b=c\\naa=x\\n' > b; [ "$(effective a a b)" = b=c ] && ! effective z a b""",
        ),
        (
            "batch_status",
            "batch CMD ARGS... invokes CMD once per argument and prints the number of failures. Preserve whitespace and continue after failure.",
            """batch(){ local c=$1 n=0;shift;for f in "$@";do "$c" "$f" || n=$((n+1));done;echo "$n"; }""",
            """check(){ [ "$1" = 'a b' ]; }; [ "$(batch check x 'a b' z)" = 2 ] && [ "$(batch check)" = 0 ]""",
        ),
        (
            "latency",
            "p95 reads positive integer milliseconds on stdin, one per line. Print nearest-rank 95th percentile or NA on empty input.",
            """p95(){ sort -n | awk '{a[NR]=$1}END{if(NR)print a[int((NR*95+99)/100)];else print "NA"}'; }""",
            """[ "$(printf '%s\\n' {20..1} | p95)" = 19 ] && [ "$(p95 </dev/null)" = NA ]""",
        ),
        (
            "missing_jobs",
            "missing EXPECTED DONE prints sorted unique lines in EXPECTED absent from DONE, preserving spaces. Files may be unsorted.",
            """missing(){ comm -23 <(sort -u "$1") <(sort -u "$2"); }""",
            """printf 'x y\\nz\\na\\na\\n' > a; printf 'z\\n' > b; [ "$(missing a b)" = "$(printf 'a\\nx y')" ] && [ -z "$(missing b a)" ]""",
        ),
        (
            "active_requests",
            "active reads timestamp, ID and BEGIN or END as space-separated columns in time order. Print sorted IDs whose last event is BEGIN.",
            """active(){ awk '{s[$2]=$3}END{for(i in s)if(s[i]=="BEGIN")print i}' | sort; }""",
            """[ "$(printf '0 a BEGIN\\n1 a END\\n2 b BEGIN\\n3 a BEGIN\\n4 c END\\n'|active)" = "$(printf 'a\\nb')" ] && [ -z "$(active </dev/null)" ]""",
        ),
        (
            "dedupe_lines",
            "unique reads stdin, prints first occurrence of each complete line in original order, including a blank line.",
            """unique(){ awk '!a[$0]++'; }""",
            """printf 'x\\n\\ny\\nx\\n\\ny\\n'|unique > out; printf 'x\\n\\ny\\n' > want; cmp out want""",
        ),
        (
            "summarize_status",
            "codes reads space-delimited service and HTTP status from stdin. Print each service and its count of 500..599 codes, including zero, sorted by service.",
            """codes(){ awk '{v[$1]+=($2>=500&&$2<=599)}END{for(i in v)print i,v[i]}'|sort; }""",
            """[ "$(printf 'b 500\\na 429\\nb 503\\na 600\\n'|codes)" = "$(printf 'a 0\\nb 2')" ]""",
        ),
        (
            "block_extract",
            "blocks prints lines strictly inside BEGIN and END marker lines from stdin. Multiple well-formed blocks, no nesting. Preserve whitespace.",
            """blocks(){ awk '/^BEGIN$/{b=1;next}/^END$/{b=0;next}b'; }""",
            """[ "$(printf 'a\\nBEGIN\\n x\\nEND\\nz\\nBEGIN\\ny\\nEND\\n' | blocks)" = "$(printf ' x\\ny')" ]""",
        ),
        (
            "threshold_streak",
            "streak LIMIT prints longest consecutive run of stdin integers strictly greater than LIMIT. Empty input gives zero.",
            """streak(){ awk -v k="$1" '{if($1>k)n++;else n=0;if(n>m)m=n}END{print m+0}'; }""",
            """[ "$(printf '7\\n8\\n5\\n6\\n9\\n8\\n'|streak 5)" = 3 ] && [ "$(streak 8 </dev/null)" = 0 ]""",
        ),
    ]
    for name, desc, ref, test in specs:
        yield Task(
            "bash",
            name,
            shell + "\n" + desc,
            ref,
            {
                "test": "source solution.sh || exit 1\n"
                + test
                + " || exit 1\necho PASS\n"
            },
            "Expert"
            if name in ("config_update", "rollback", "rotated_errors")
            else "Advanced",
        )
