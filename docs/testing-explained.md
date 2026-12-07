# How the code tests work

The model supplies a function. The benchmark supplies a separate test program that calls it with controlled inputs and checks the results. The model's initial prompt contains the task description and required interface; the test program is withheld from that prompt. “Hidden” means withheld during evaluation: the test source is public in this repository.

## Why C code without `main()` compiles

![Compile the model function, then link the test program](diagrams/technical-01-c-compilation.svg)

The implementation is in [`grade()` in eval_code.py](../scripts/eval_code.py). For each answer it creates a temporary directory and writes two files:

| File | Supplied by | Contents |
|---|---|---|
| `solution.c` | Model, after code extraction | The requested function and any helper functions |
| `test.c` | Repository, from `task["test"]` | Function declarations, controlled inputs, expected answers, checks and `main()` |

For a pinned run, the evaluator executes these commands:

```sh
cc -std=gnu11 -O1 -Wall -Dmain=solution_unused_main \
   -c solution.c -o solution.o
cc test.c solution.o -o test_bin
./test_bin
```

`-c` means **compile only**: it creates an object file, not a runnable program. That step does not require `main()`. The next command compiles `test.c` and links it with `solution.o`. The test program supplies `main()`, and the linker connects its calls to the model's function definition. If the model includes its own `main()`, the first command renames it to avoid a duplicate entry point.

A function declaration such as `int is_prime(int n);` in `test.c` tells the compiler the function's interface. Its implementation comes from `solution.o`.

## Where the controlled inputs are defined

![Controlled inputs, expected answers and result checking](diagrams/technical-02-controlled-inputs.svg)

Each task in [`scripts/eval_code.py`](../scripts/eval_code.py) has a `test` field containing the complete C test program. These arguments are function calls written into that program, not command-line arguments or values chosen by the model.

For example, the actual `is_prime` test contains:

```c
static void check(int n, int want) {
    int got = is_prime(n);
    if ((got != 0) != (want != 0)) {
        printf("FAIL is_prime(%d)=%d want %d\n", n, got, want);
        fails++;
    }
}

int main(void) {
    check(2,1); check(3,1); check(5,1); check(7,1);
    check(97,1); check(7919,1);
    check(0,0); check(1,0); check(-3,0); check(4,0);
    check(9,0); check(91,0); check(100,0);
    if (!fails) printf("PASS\n");
    return fails ? 1 : 0;
}
```

The first argument is the input. The second is the expected answer. `check(4, 0)` calls `is_prime(4)` and expects false. This particular checker compares zero versus nonzero, rather than requiring exactly `1` for true. Other tasks compare exact integers, strings, modified arrays, file contents or structural properties.

## Compiling is not passing

This answer compiles successfully but fails the tests:

```c
int is_prime(int n) {
    return n > 1;
}
```

It claims that `4` is prime. The real evaluator reports:

```text
wrong_answer: FAIL is_prime(4)=1 want 0
```

A C trial passes only when the executable exits with status `0` **and** its output contains `PASS`. The evaluator also records missing code, compilation errors, linking errors, execution timeouts and wrong answers. Request failures are recorded separately by the evaluation loop. Passing the finite test set does not prove correctness for every possible input.

## Python, Bash and self-repair

| Suite | How the code is checked |
|---|---|
| [Python](../scripts/eval_python.py) | Writes `solution.py` and the task's `test.py`; runs the test program, which uses the generated code and checks its behavior. |
| [Bash](../scripts/eval_bash.py) | Writes `solution.sh` and the task's `test.sh`; runs the test script against the generated functions. |
| [Self-repair](../scripts/eval_repair.py) | Uses the same language graders, then sends failed code and compiler/test diagnostics back to the model for another attempt, up to five total rounds. |

Python and Bash also require exit status `0` and a `PASS` marker. Regular coding and brutal evaluations use independent trials without feedback. Self-repair is a separate test: diagnostics can reveal information about a failed check, and that feedback is deliberately part of the measurement.

The model's code runs as a local subprocess with a timeout in a temporary directory. The temporary directory is workspace separation, not a security sandbox.

## Diagram sources

The editable drawing scripts are in [`docs/diagrams`](diagrams/). With Matplotlib installed, run `python docs/diagrams/render-technical.py` from the repository root to regenerate the introductory and technical SVG/PNG diagrams.


## Request timeouts

The standalone speed/basic-quality runner (`scripts/bench.py`) defaults to `--timeout 1200` (20 minutes), matching the explicit timeout used by the current AMD sweep. This replaces its older 180-second default, which could cut off slow inference. Use `--timeout SECONDS` to override it.

The timeout prevents an unresponsive server or stalled connection from holding up the benchmark indefinitely. Twenty minutes gives slow models and long prompt processing more headroom while retaining a finite waiting limit. It is not a maximum runtime per model, per suite, or an accuracy threshold.

The request clients use `httpx.Timeout(timeout, connect=5.0)`: the supplied value controls read, write and connection-pool waits, while establishing a connection has a separate five-second limit. The read timeout measures the wait for a chunk of network data, not total response duration. A streaming response may therefore take longer than 20 minutes if data keeps arriving. See [HTTPX timeout semantics](https://www.python-httpx.org/advanced/timeouts/).

These settings do not change token budgets, generated-code execution limits, or separate startup/compatibility probes. For example, `run-pinned.sh` still uses a 180-second raw-completion warmup, a 300-second chat probe and a separate server readiness limit. Its speed benchmark already explicitly requests 1,200 seconds. Existing AMD jobs also already use 1,200 seconds, so they need no restart and prior results are unchanged.
