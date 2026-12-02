import runpy
from pathlib import Path
ns=runpy.run_path(str(Path(__file__).with_name('render-friendly.py')))
canvas,box,arrow,line,note,save=[ns[n] for n in ['canvas','box','arrow','line','note','save']]
BLUE,TEAL,AMBER,INK,MUTED=[ns[n] for n in ['BLUE','TEAL','AMBER','INK','MUTED']]
f,a=canvas('Why C code does not need its own main()','The model supplies the function. The benchmark supplies the test program.')
box(a,.65,4.6,3.5,1.65,'1. Write the function','Saved as solution.c\nint is_prime(int n) { … }',color=BLUE)
box(a,4.75,4.6,3.5,1.65,'2. Compile the code','cc … -c solution.c\nProduces solution.o',color=BLUE)
box(a,8.85,4.6,3.5,1.65,'Object file','Compiled function code\nNot an executable yet',color=TEAL)
arrow(a,(4.15,5.42),(4.75,5.42));arrow(a,(8.25,5.42),(8.85,5.42))
box(a,.65,1.65,3.5,1.85,'Test program','Saved as test.c\nContains main(), test inputs\nand expected answers',color=AMBER)
box(a,4.75,1.65,3.5,1.85,'3. Link the files','cc test.c solution.o\n-o test_bin\nNow there is a main()',color=BLUE)
box(a,8.85,1.65,3.5,1.85,'4. Run the tests','./test_bin\nmain() calls is_prime()\nand checks its answers',color=TEAL)
arrow(a,(4.15,2.57),(4.75,2.57));arrow(a,(8.25,2.57),(8.85,2.57))
line(a,[(10.6,4.6),(10.6,4.05),(6.5,4.05)]);arrow(a,(6.5,4.05),(6.5,3.5))
note(a,'The -c option skips linking, so no main() is needed yet. Any model-written main() is renamed during compilation.')
save(f,'technical-01-c-compilation')

f,a=canvas('How inputs and expected answers are checked','Inside each task’s test code in scripts/eval_code.py—not in the model’s initial prompt.')
box(a,.65,4.5,4.2,1.8,'Known test cases','check(2, 1)     → prime\ncheck(4, 0)     → not prime\ncheck(7919, 1)  → prime',color=AMBER)
box(a,5.45,4.5,3.0,1.8,'Call the function','For check(4, 0):\ngot = is_prime(4)',color=BLUE)
box(a,9.05,4.5,3.3,1.8,'Compare results','Actual: got\nExpected: 0\nDo they agree?',color=TEAL)
arrow(a,(4.85,5.4),(5.45,5.4));arrow(a,(8.45,5.4),(9.05,5.4))
box(a,.65,1.65,5.6,1.7,'All checks pass','Test prints PASS and exits with code 0\nThe evaluator records a passing trial',color=TEAL)
box(a,6.95,1.65,5.4,1.7,'A check fails','Reports actual vs expected; exits 1\nRecorded as wrong_answer',color=AMBER)
line(a,[(10.7,4.5),(10.7,3.9),(3.45,3.9)]);arrow(a,(3.45,3.9),(3.45,3.35));arrow(a,(9.65,3.9),(9.65,3.35))
a.text(6.5,1.05,'Example: “return n > 1;” compiles—but wrongly says 4 is prime, so it fails.',ha='center',fontsize=15,color=INK)
note(a,'This task compares zero vs nonzero. Other tasks check exact values, strings, arrays, files or graph structure.')
save(f,'technical-02-controlled-inputs')
