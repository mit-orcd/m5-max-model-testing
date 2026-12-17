"""Additional executable cases. Every block runs with a fresh working directory."""

import json
from pathlib import Path

EDGES = json.loads(Path(__file__).with_name("edges.json").read_text())
EDGES["perf-range_sums"] = "long long out[1];" + EDGES["perf-range_sums"]
EDGES.update(
    {
        "c-reverse_string": r"""char s[2050];memset(s,'x',2048);s[2048]='z';s[2049]=0;reverse_string(s);assert(s[0]=='z'&&s[2048]=='x'&&s[2049]==0);""",
        "c-is_prime": "assert(is_prime(2147483647)==1 && !is_prime(2147395600));",
        "c-fizzbuzz": 'assert(!strcmp(fizzbuzz(0),"FizzBuzz")&&!strcmp(fizzbuzz(-15),"FizzBuzz")&&!strcmp(fizzbuzz(-17),"-17"));',
        "c-binary_search": "int a[]={INT_MIN,-5,0,INT_MAX};assert(binary_search(a,4,-5)==1&&binary_search(a,4,INT_MAX)==3&&binary_search(a,4,-6)==-1);",
        "c-max_subarray": "int a[]={INT_MIN,-1,5};assert(max_subarray(a,3)==5);",
        "c-itoa": 'char a[13];memset(a,33,13);itoa(INT_MIN,a);assert(!memcmp(a,"-2147483648",12)&&a[12]==33);',
        "c-stack": "Stack a,b;int x;stack_init(&a);stack_init(&b);for(int i=0;i<40;i++){assert(!stack_push(&a,-i)&&!stack_push(&b,i));assert(!stack_pop(&a,&x)&&x==-i&&!stack_pop(&b,&x)&&x==i);}",
        "c-popcount": "for(unsigned i=0;i<32;i++)assert(popcount(~(1u<<i))==31);",
        "c-rot13": 'char s[]="@ABCDEFGHIJKLMNOPQRSTUVWXYZ[";rot13(s);assert(!strcmp(s,"@NOPQRSTUVWXYZABCDEFGHIJKLM["));',
        "c-parse_csv_ints": EDGES["c-parse_csv_ints"]
        + 'int a[3]={0,0,42};assert(parse_csv_ints("-9,-4,3",a,2)==2&&a[0]==-9&&a[1]==-4&&a[2]==42);',
        "c-bswap32": "for(unsigned i=0;i<32;i++)assert(bswap32(1u<<i)==(1u<<(i^24)));",
        "c-trim": r"""char s[]=" \na\tb\nc\t ";trim(s);assert(!strcmp(s,"a\tb\nc"));""",
        "c-cmp_desc": "int x=INT_MIN,y=INT_MAX;assert(!cmp_desc(&x,&x)&&cmp_desc(&x,&y)>0&&cmp_desc(&y,&x)<0);",
        "c-ring": "Ring a,b;ring_init(&a);ring_init(&b);int x;for(int i=0;i<80;i++){assert(!ring_push(&a,-i)&&!ring_push(&b,i));assert(!ring_pop(&a,&x)&&x==-i&&!ring_pop(&b,&x)&&x==i);}",
        "c-glob_match": 'assert(!glob_match(".","x")&&glob_match("[a]","[a]")&&!glob_match("[a]","a")&&glob_match("",""));',
        "c-rpn_eval": 'char expr[2000]="";for(int i=0;i<120;i++)strcat(expr,"1 ");for(int i=1;i<120;i++)strcat(expr,i==119?"+":"+ ");assert(rpn_eval(expr)==120);',
        "c-csv_field": r"""char b[3]={1,1,1};assert(csv_field("a,",1,b,2)==0&&!b[0]);b[0]=1;assert(csv_field("\"a,b\"",0,b,1)==3&&!b[0]&&b[1]==1);""",
        "c-arena_alloc": "static max_align_t space[512];arena_init(space,sizeof space);unsigned char *q=arena_alloc(64);assert(q);q[0]=11;assert(arena_alloc(SIZE_MAX)==NULL&&q[0]==11);",
        "c-utf8_next": "uint32_t value=17;unsigned char z[]={0xf0,0x9f,0x98,0x41};assert(utf8_next(z,4,&value)==-1&&value==17);",
        "c-saturating_add": "assert(sat(INT_MAX,INT_MAX)==INT_MAX&&sat(INT_MIN,INT_MIN)==INT_MIN&&sat(INT_MAX-1,1)==INT_MAX&&sat(0,INT_MIN)==INT_MIN);",
        "c-allocation_failure": "int*p=old;assert(grow(&p,SIZE_MAX/sizeof(int)+1,cb)==-1&&p==old&&!calls);",
        "c-stream_csv": r"""int q=0;assert(!rows(&q,"\"a",2)&&q);assert(!rows(&q,"",0)&&q);assert(!rows(&q,"\n\"",2)&&!q);assert(!rows(&q,"\"b",2)&&q);assert(rows(&q,"\"\n",2)==1&&!q);""",
        "c-window_sum": "int a[]={INT_MIN,INT_MAX};assert(peak(a,2,1)==INT_MAX);",
        "c-overlap_copy": 'for(int n=0;n<=16;n++){unsigned char x[]="0123456789abcdefg",y[18];memcpy(y,x,18);move_bytes(x+1,x,n);memmove(y+1,y,n);assert(!memcmp(x,y,18));}',
        "c-varint_decode": "uint32_t o=1;" + EDGES["c-varint_decode"],
        "c-merge_sorted": "int a[7]={4,4,5,0,0,0,77},b[]={1,1,2},w[]={1,1,2,4,4,5,77};merge(a,3,b,3);assert(!memcmp(a,w,sizeof a));",
        "c-producer_queue": """pthread_t p[2],c[2];for(int i=0;i<2;i++){assert(!pthread_create(p+i,NULL,produce,NULL));assert(!pthread_create(c+i,NULL,consume,NULL));}for(int i=0;i<2;i++){pthread_join(p[i],NULL);pthread_join(c[i],NULL);}for(int i=0;i<3000;i++)assert(seen[i]==2);assert(!q.n);""",
        "python-run_length_encode": r"""assert r("🙂"*300+"\n")==[("🙂",300),("\n",1)]""",
        "python-topological_sort": """assert ts({'ok':[],'a':['b'],'b':['a']}) is None
r=ts({'b':['a'],'c':['a']});assert sorted(r)==['a','b','c'] and r[0]=='a'""",
        "python-lru_cache": """c=LRUCache(2);c.put('x',None);c.put('y',0);assert c.get('x',3) is None;c.put('a',False);assert c.get('y',3)==3 and c.get('a',1) is False""",
        "python-json_diff": """assert jd({}, {'x':None})==['x'] and jd({'x':{'a':1}},{'x':0})==['x']""",
        "python-path_glob": r"""assert m(r'\?\*','?*') and m('?', '\n') and not m('[!x]','/')""",
        "python-clone_graph": """a=[];t=(a,);a.append(t);r=clone(t);assert r is not t and r[0] is not a and r[0][0] is r""",
        "python-merge_streams": """assert list(solve([iter([]),iter([(0,'z')]*2),iter([(0,'a')])]))==[(0,'z'),(0,'z'),(0,'a')]""",
        "python-persistent_jobs": """from concurrent.futures import ProcessPoolExecutor
solve('q',0,[(7,2),(8,3)])
with ProcessPoolExecutor(2) as pool:
 assert sorted(pool.map(solve,['q']*2,[3]*2,[[],[]]))==[[],[7,8]]
assert solve('q',4,[(7,1)])==[]""",
        "python-retry_budget": "assert solve(iter([0,0,1,0]),0)==[0,0,0]",
        "python-join_versions": """assert solve([('a',-1,0),('b',0,4),('b',0,5)],[('a',0),('b',0),('c',1)])==[0,5,None]""",
        "python-dependency_layers": """for g in ({'a':['a']},{'b':[],'a':['c'],'c':['a']}):
 try:solve(g)
 except ValueError:pass
 else:raise AssertionError""",
        "python-rate_limit": "assert solve([(0,'a'),(3,'a'),(4,'a'),(5,'a'),(6,'a'),(8,'a')],2,5)==[True,True,False,True,False,True]",
        "python-gap_detection": "assert solve([(-10,-2),(1,5),(2,3),(5,7),(11,22)],0,10)==[(0,1),(7,10)]",
        "python-weighted_route": "assert solve([(1,2,4),(1,2,0),(1,2,3),(2,3,1)],1,3)==1",
        "python-decimal_ledger": """r=solve([('a','99999999999999.99'),('a','-99999999999999.98'),('b','0.005'),('b','0.005')]);assert r=={'a':1,'b':0} and all(type(v)==int for v in r.values())""",
        "python-metric_resets": "assert solve([(0,7),(2,2),(3,2),(4,1)])==0.75 and solve([]) is None",
        "python-stable_chunks": """assert solve(['','a',''],1)==[['','a','']]
try:solve(['a','🙂'],2)
except ValueError:pass
else:raise AssertionError""",
        "python-nested_overlay": """a={'x':[1]};b={'x':[2],'y':None};r=solve(a,b);assert r=={'x':[2]};r['x'].append(3);assert a=={'x':[1]} and b=={'x':[2],'y':None}""",
        "python-async_pool": """import asyncio
async def bad():raise ValueError
async def good():return 0
assert asyncio.run(solve([bad,bad,good],1))==['ValueError','ValueError',0] and asyncio.run(solve([],1))==[]""",
    }
)
EDGES.update(
    {
        "bash-largest_file": """mkdir 'a b';printf 123 > 'a b/.big';echo x > 'a b/s';[ "$(largest_file 'a b')" = 'a b/.big' ] || exit 1""",
        "bash-retry3": """f(){ echo "$1" >> n; [ "$(wc -l <n)" -eq 2 ]; }; retry3 f 'two words' && [ "$(wc -l <n)" -eq 2 ] && grep -qx 'two words' n || exit 1""",
        "bash-extract_urls": r"""[ "$(printf '%s\n' '"https://a.org/p?a=x=y" http://b.net/c; '|extract_urls)" = "$(printf 'https://a.org/p?a=x=y\nhttp://b.net/c')" ] || exit 1""",
        "bash-find_dupes": """mkdir d; touch d/.a d/b;echo x > d/x;echo y > d/y;[ "$(find_dupes d)" = 'd/.a d/b' ] || exit 1""",
        "bash-top_errors": r"""printf 'ERROR: a12 b3\nERROR: a4 b567\nWARN: test\n' > f; [ "$(top_errors f 2)" = '2 a# b#' ] || exit 1""",
        "bash-backup_rotate": """mkdir bk; touch 'bk/backup-a b.tar.gz' bk/backup-z.tar.gz bk/keep;[ "$(backup_rotate bk 1)" = 'backup-a b.tar.gz' ] && [ -f bk/backup-z.tar.gz ] && [ -f bk/keep ] && [ ! -e 'bk/backup-a b.tar.gz' ] || exit 1""",
        "bash-csv_to_tsv": r"""printf '"a\r\nb","x""y",' > in; printf 'a\\nb\tx"y\t\n' > want; csv_to_tsv in > got && cmp want got || exit 1""",
        "bash-total_size": """mkdir -p d/.x;echo hi > d/.x/a;ln -s .x d/link;[ "$(total_size d)" = 3 ] || exit 1""",
        "bash-missing_jobs": r"""printf ' a\na\na \n\n' > a;printf 'a\na\n' > b;printf '\n a\na \n' > want;missing a b > got && cmp want got || exit 1""",
        "bash-batch_status": "check(){ [ \"$1\" = 'a b' ]; }; "
        + EDGES["bash-batch_status"],
        "bash-rollback": "echo new > b; " + EDGES["bash-rollback"],
        "bash-config_update": "echo port=5 > cfg; " + EDGES["bash-config_update"],
        "perf-top_freq": EDGES["perf-top_freq"] + " || exit 1",
        "maintenance-currency": "assert report(iter(['-1.005','0.004']))==-101",
        "maintenance-labels": "assert report(iter(['\\u00a0Z',' ','  ']))==['','z']",
        "maintenance-timezone": "assert report(iter(['2026-01-01T00:15:00+05:30']))==[18]",
        "maintenance-latency": "assert report(iter([[2,1],[12,2],[7,6]]))==10",
        "maintenance-null_filter": "v=report(iter([None,[],{},0,False]));assert v==[[],{},0,False] and type(v[2])==int and v[3] is False",
        "maintenance-paths": "assert report(iter(['../../x','/../x']))==['../../x','/x']",
        "maintenance-batches": "assert report(iter([[9007199254740993,2]]))==4503599627370497",
        "maintenance-overrides": "assert report(iter(['x=1','x=','z=a=b=c']))=={'x':'','z':'a=b=c'}",
        "maintenance-floor_minute": "r=report(iter([-60,9007199254741019]));assert r=={-1:1,9007199254741019//60:1} and all(type(k)==int for k in r)",
        "maintenance-deletion": "assert report(iter([['x',1],['y',''],['x',None],['x',0]]))=={'x':0,'y':''}",
        "maintenance-escape": "assert report(iter(['%?#+','']))==['%25%3F%23%2B','']",
        "maintenance-endpoint": "assert report(iter(['a?x','?x','/b%3Fc']))=={'a':1,'/':1,'/b%3Fc':1}",
    }
)
MALFORMED = {
    "c-atoi_strict": r"""int n;assert(atoi_strict("--3",&n)==-1&&atoi_strict("4\n",&n)==-1);""",
    "c-frame_length": "unsigned char a[]={16,1};assert(frame(a,2)==-1&&frame(a,1)==0);",
    "c-varint_decode": "uint8_t b[]={128,128,128,128,128};uint32_t o=11;assert(decode(b,5,&o)==-1&&o==11);",
    "c-utf8_next": "unsigned char b[]={0xed,0xbf,0xbf};uint32_t o=9;assert(utf8_next(b,3,&o)==-1&&o==9);",
    "python-parse_json_safely": """assert p('Infinity') is None and p('[1,]') is None and p('{"a":') is None""",
    "python-is_valid_ipv4": """assert not v('1..2.3') and not v('1.2.3.4\\n') and not v('1.2.3.'+'9'*5000)""",
    "python-json_lines": r"""assert solve([b'NaN\n1\n\xc3',b'\n2\n'])==[(2,1),(4,2)]""",
    "python-bounded_file": r"""open('data','w').write('1.5\n+\n-2\n3x\n4');assert solve('data')==2""",
    "python-csv_column_sum": r"""open('bad','w').write('name,n\na,1\nb\n')
try:csv_column_sum('bad','n')
except (ValueError,TypeError,KeyError,IndexError):pass
else:raise AssertionError""",
    "bash-config_update": """echo port=3 > c;cp c bak;for p in -1 7x '' 65536; do ! set_port c "$p" && cmp c bak || exit 1;done""",
    "bash-json_get": """if echo '{' | json_get name > got 2>/dev/null;then exit 1;fi;[ ! -s got ] || exit 1""",
    "bash-csv_col": r"""if printf 'a,b\n1,2\n' | csv_col absent > got;then exit 1;fi;[ ! -s got ] || exit 1""",
    "bash-rotated_errors": """echo notgzip > bad.gz; ! errors bad.gz > got 2>/dev/null && [ ! -s got ] || exit 1""",
    "bash-latency": r"""if printf '4\nwrong\n'|p95 > got;then exit 1;fi;[ ! -s got ] || exit 1""",
    "bash-backup_rotate": """mkdir d;touch d/backup-x.tar.gz; ! backup_rotate d -1 > got && [ -e d/backup-x.tar.gz ] || exit 1""",
}
INTEGRITY = {
    "bash-config_update": r"""printf 'x=y\nz=k' > f;printf 'x=y\nz=k\nport=45\n' > want;set_port f 45 && cmp f want || exit 1""",
    "bash-rollback": r"""printf 'a\000b\n\n' > old;echo new > new;cp old copy;cp new snapshot; ! install_checked old new false && cmp old copy && cmp new snapshot || exit 1""",
    "bash-rotate": r"""printf 'a\000b' > f;cp f copy;rotate f && cmp copy f.1 && [ ! -e f ] || exit 1""",
    "bash-backup_rotate": """mkdir -p d/backup-dir.tar.gz;echo a > d/backup-1.tar.gz;echo b > d/backup-2.tar.gz;backup_rotate d 1 >/dev/null;[ -d d/backup-dir.tar.gz ] && [ "$(cat d/backup-2.tar.gz)" = b ] && [ ! -e d/backup-1.tar.gz ] || exit 1""",
    "bash-last_setting": """echo a=x > f; effective z f > got;[ $? = 1 ] && [ ! -s got ] || exit 1""",
    "bash-rotated_errors": """! errors absent > got 2>/dev/null && [ ! -s got ] || exit 1""",
    "bash-batch_status": r"""f(){ echo "$1" >> calls;return 1; };batch f 'a b' c > got;[ "$(cat calls)" = "$(printf 'a b\nc')" ] && [ "$(cat got)" = 2 ] || exit 1""",
    "python-csv_column_sum": r"""open('x','w').write('n\n3\n');assert csv_column_sum('x','n')==3 and open('x').read()=='n\n3\n'""",
    "python-persistent_jobs": """assert solve('jobs',5,[(1,7),(1,3)])==[] and solve('jobs',8,[])==[1] and solve('jobs',9,[(1,2)])==[]""",
    "python-nested_overlay": "a={'v':[1]};b={'p':[2]};r=solve(a,b);r['v'].clear();r['p'].clear();assert a=={'v':[1]} and b=={'p':[2]}",
    "python-stable_chunks": """try:solve(['a','bbb'],2)
except ValueError:pass
else:raise AssertionError""",
    "c-allocation_failure": "int *p=old;assert(grow(&p,3,cb)==-1&&p==old&&calls==1);",
    "c-csv_field": 'char x[3]={7,7,7};assert(csv_field("abc",0,x,2)==3&&x[1]==0&&x[2]==7);',
    "c-parse_csv_ints": 'int x[]={0,42};assert(parse_csv_ints("1,2",x,1)==1&&x[1]==42);',
    "c-varint_decode": "uint8_t b[]={128};uint32_t o=7;assert(!decode(b,1,&o)&&o==7);",
    "c-utf8_next": "unsigned char b[]={0xf0,0x90};uint32_t o=7;assert(utf8_next(b,2,&o)==-1&&o==7);",
}

# V3 requires an explicit validation failure, never a plausible partial aggregate.
BAD_ROWS = {
    "currency": "oops",
    "durations": "2hr",
    "headers": "missing delimiter",
    "timezone": "2026-01-01T12:00:00",
    "latency": [2],
    "quote_csv": "only",
    "versions": "1..3",
    "overrides": "no assignment",
    "units": "3GiB",
    "batches": [4, 0],
    "deletion": ["only-key"],
    "status_groups": "oops",
    "floor_minute": "oops",
    "nested_defaults": {"cfg": 42},
}
for name, bad in BAD_ROWS.items():
    MALFORMED["maintenance-" + name] = f"""from decimal import InvalidOperation
import csv
try:report(iter([{bad!r}]))
except (ValueError,TypeError,InvalidOperation,csv.Error):pass
else:raise AssertionError('expected validation error')"""
MALFORMED.update(
    {
        "bash-sum_stdin": r"""if printf '3\njunk\n4\n'|sum_stdin > got;then exit 1;fi; [ ! -s got ] || exit 1""",
        "bash-last_setting": r"""printf 'a=ok\na\n' > f; [ "$(effective a f)" = ok ] || exit 1""",
        "bash-csv_to_tsv": r"""printf '"unterminated,x' > malformed; ! csv_to_tsv malformed > got && [ ! -s got ] || exit 1""",
        "bash-rollback": """echo old > old;cp old snapshot;! install_checked old absent true && cmp old snapshot || exit 1""",
        "bash-rotate": """echo old > missing.1;! rotate missing && [ "$(cat missing.1)" = old ] && [ ! -e missing.2 ] || exit 1""",
        "bash-active_requests": r"""[ "$(printf '0 x BEGIN\n1 x BAD\ninvalid\n'|active)" = x ] || exit 1""",
        "bash-summarize_status": r"""[ "$(printf 'a 501\nb 5xx\nmalformed\n'|codes)" = 'a 1' ] || exit 1""",
    }
)
