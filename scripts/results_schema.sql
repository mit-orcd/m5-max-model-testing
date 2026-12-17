PRAGMA user_version = 6;
PRAGMA foreign_keys = ON;
CREATE TABLE machines(id TEXT PRIMARY KEY, directory TEXT UNIQUE, spec TEXT NOT NULL);
CREATE TABLE models(family TEXT PRIMARY KEY);
CREATE TABLE model_aliases(machine TEXT REFERENCES machines, target TEXT, family TEXT REFERENCES models,
    PRIMARY KEY(machine,target));
CREATE TABLE model_variants(id INTEGER PRIMARY KEY, family TEXT REFERENCES models, model TEXT, weights TEXT,
    UNIQUE(family,model,weights));
CREATE TABLE artifacts(id INTEGER PRIMARY KEY, machine TEXT REFERENCES machines, path TEXT, sha256 TEXT,
    kind TEXT, UNIQUE(machine,path));
CREATE TABLE benchmarks(suite TEXT PRIMARY KEY, category TEXT);
CREATE TABLE problems(id INTEGER PRIMARY KEY, suite TEXT REFERENCES benchmarks, task TEXT, UNIQUE(suite,task));
CREATE TABLE runs(
    id INTEGER PRIMARY KEY, artifact INTEGER REFERENCES artifacts, machine TEXT, target TEXT,
    variant INTEGER REFERENCES model_variants, suite TEXT REFERENCES benchmarks, component TEXT,
    recorded_at TEXT, utc TEXT, time_source TEXT, profile TEXT, version TEXT, payload TEXT NOT NULL,
    eligible INTEGER NOT NULL, breadth INTEGER NOT NULL, selected INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY(machine,target) REFERENCES model_aliases, UNIQUE(artifact,component));
CREATE INDEX selected_prefix ON runs(machine, target||'-'||suite) WHERE selected;
CREATE INDEX lookup ON runs(machine,suite,target,selected);
CREATE TABLE trials(
    run INTEGER REFERENCES runs, problem INTEGER REFERENCES problems, condition TEXT, trial INTEGER,
    status TEXT, time_s REAL, completion_tokens INTEGER, temperature REAL, note TEXT,
    PRIMARY KEY(run,problem,condition,trial)) WITHOUT ROWID;
CREATE VIEW run_history AS
    SELECT r.id,r.machine,m.family,r.target,v.weights,r.suite,r.component,r.recorded_at,r.utc,
           r.time_source,r.profile,r.version,r.selected,a.path,a.sha256,
           count(t.trial) AS observations,sum(CASE WHEN r.suite='framing' THEN t.status IN ('slow','fast') WHEN r.suite NOT IN ('speed','decode','prefill','concurrency') THEN t.status='pass' END) AS passes,sum(t.time_s) AS seconds
    FROM runs r JOIN artifacts a ON a.id=r.artifact JOIN model_variants v ON r.variant=v.id
    JOIN models m ON m.family=v.family LEFT JOIN trials t ON t.run=r.id GROUP BY r.id;
CREATE VIEW coding_trials AS
    SELECT r.machine,r.target,r.suite,p.task,t.trial,t.temperature,t.status,t.time_s,
           t.completion_tokens,t.note AS failure_note
    FROM trials t JOIN problems p ON t.problem=p.id JOIN runs r ON r.id=t.run
    JOIN benchmarks b ON b.suite=r.suite WHERE r.selected AND b.category='coding';
CREATE VIEW missing_tests AS
    SELECT a.machine,a.target,a.family,b.suite,
           CASE WHEN count(r.id)>0 THEN 'no eligible run' ELSE 'missing' END AS reason
    FROM model_aliases a CROSS JOIN benchmarks b
    LEFT JOIN runs r ON r.machine=a.machine AND r.target=a.target AND b.suite=r.suite
    WHERE b.category IN ('coding','repair','scenario','operations','quality','speed')
    AND b.suite NOT IN ('decode','prefill','ceval-all')
    AND NOT EXISTS (SELECT 1 FROM coverage c WHERE c.machine=a.machine
        AND c.target=a.target AND c.suite=b.suite)
    GROUP BY a.machine,a.target,b.suite;

-- Match alternate operations aliases only when the saved GGUF filename also agrees.
CREATE VIEW coverage AS
    SELECT DISTINCT machine,target,suite FROM runs
    WHERE selected AND (suite!='operations' OR json_extract(payload,'$.complete')=1)
    UNION
    SELECT c.machine,c.target,'operations' FROM runs c
    JOIN model_variants cv ON cv.id=c.variant
    JOIN runs o ON o.machine=c.machine AND o.suite='operations' AND o.selected
    JOIN model_variants ov ON ov.id=o.variant
    WHERE c.selected AND c.suite='ceval' AND cv.family=ov.family AND cv.weights!=''
      AND cv.weights=ov.weights AND json_extract(o.payload,'$.complete')=1;

CREATE VIEW package_changes AS
    SELECT r.machine,target,group_concat(DISTINCT weights) AS packages
    FROM runs r JOIN model_variants v ON v.id=r.variant JOIN benchmarks USING(suite)
    WHERE selected AND category='coding' AND weights!=''
    GROUP BY r.machine,target HAVING count(DISTINCT weights)>1;

CREATE VIEW coding_history AS
    SELECT h.*, round(100.0*passes/observations,2) AS pass_percent
    FROM run_history h JOIN benchmarks USING(suite)
    WHERE category='coding' AND observations>0;

-- The original V1 tables stay intact. A V2 trial has a different rubric and key.
CREATE VIEW v1_history AS SELECT 1 AS benchmark_version,* FROM run_history;
CREATE TABLE v1_grade_review(run INTEGER REFERENCES runs, task TEXT, trial INTEGER,
    recorded INTEGER, reviewed INTEGER, PRIMARY KEY(run,task,trial));
CREATE TABLE v2_tasks(id TEXT PRIMARY KEY, suite TEXT NOT NULL, name TEXT NOT NULL, tier TEXT,
    fingerprint TEXT NOT NULL, prompt TEXT NOT NULL, early_prompt TEXT, family TEXT, variant TEXT);
CREATE TABLE v2_runs(id TEXT PRIMARY KEY, machine TEXT REFERENCES machines, target TEXT, model TEXT,
    weights TEXT, runtime TEXT, started_at TEXT, finished_at TEXT, config TEXT NOT NULL,
    complete INTEGER, current_revision INTEGER, path TEXT UNIQUE, sha256 TEXT);
CREATE TABLE v2_attempts(run TEXT REFERENCES v2_runs, task TEXT, trial INTEGER, fingerprint TEXT,
    started_at TEXT, seconds REAL CHECK(seconds>=0), passed INTEGER, score REAL CHECK(score BETWEEN 0 AND 100),
    grade TEXT, answers TEXT, finish TEXT, usage TEXT, PRIMARY KEY(run,task,trial));
CREATE VIEW v2_history AS SELECT 2 AS benchmark_version,r.id,r.machine,r.target,r.weights,r.runtime,
    r.started_at,r.complete,r.current_revision,r.path,count(a.task) AS attempts,
    count(DISTINCT a.task) AS attempted,sum(a.passed) AS passes,sum(a.seconds) AS seconds
    FROM v2_runs r LEFT JOIN v2_attempts a ON r.id=a.run GROUP BY r.id;
CREATE VIEW v2_missing AS SELECT r.id AS run,t.id AS task,
    json_extract(r.config,'$.trials')-count(a.trial) AS remaining
    FROM v2_runs r CROSS JOIN v2_tasks t LEFT JOIN v2_attempts a ON a.run=r.id AND a.task=t.id
    WHERE r.current_revision GROUP BY r.id,t.id HAVING remaining>0;

-- Keep each original trial immutable. A recovery runs on the recorded execution host.
CREATE TABLE budget_plan(key TEXT PRIMARY KEY, version INTEGER, machine TEXT, target TEXT, suite TEXT,
    task TEXT, trial INTEGER, condition TEXT, source TEXT, spec TEXT);
CREATE TABLE budget_replays(key TEXT PRIMARY KEY REFERENCES budget_plan, machine TEXT, started_at TEXT,
    seconds REAL CHECK(seconds>=0), passed INTEGER, score REAL, config TEXT, record TEXT);
CREATE TABLE budget_loop_reruns(key TEXT PRIMARY KEY REFERENCES budget_replays, machine TEXT, started_at TEXT,
    seconds REAL CHECK(seconds>=0), passed INTEGER, score REAL, config TEXT, record TEXT);
CREATE TABLE budget_errors(path TEXT, sequence INTEGER, error TEXT, PRIMARY KEY(path,sequence));
CREATE VIEW budget_history AS
    WITH effective AS (
      SELECT *,1 AS rerun FROM budget_loop_reruns
      UNION ALL SELECT *,0 FROM budget_replays WHERE key NOT IN (SELECT key FROM budget_loop_reruns)
    )
    SELECT p.key,p.version,p.machine AS original_machine,p.target,p.suite,p.task,p.trial,p.condition,
    p.source,json_extract(p.spec,'$.original_weights') AS original_weights,
    b.machine AS replay_machine,json_extract(b.config,'$.weights') AS replay_weights,
    b.started_at,b.seconds,b.passed,b.score,
    CASE WHEN b.key IS NULL THEN 'pending' WHEN b.passed IS NULL THEN 'incomplete'
         WHEN b.passed=1 THEN 'recovered' ELSE 'incorrect' END AS outcome,
    json_extract(b.record,'$.usage') AS usage,
    b.rerun AS loop_rerun, json_extract(b.record,'$.grade.loops') IS NOT NULL AS loop_detected
    FROM budget_plan p LEFT JOIN effective b ON b.key=p.key;
CREATE VIEW budget_trials AS
    SELECT CASE WHEN r.current_revision THEN 'V2.2'
          WHEN json_extract(r.config,'$.revision')='3525478b2d4ddd445a1fbdd4e30c104af10c09c69e55df29c3e3e9ddb1a85d55' THEN 'V2.1'
          ELSE 'V2.0' END AS profile, r.machine, r.target, r.id AS run, t.suite,a.task,a.trial,
          CASE WHEN json_extract(a.grade,'$.reason')='truncated' THEN NULL ELSE a.passed END AS accepted,
          a.seconds,a.usage,json_extract(a.grade,'$.loops') IS NOT NULL AS loop_detected FROM v2_attempts a JOIN v2_runs r ON a.run=r.id LEFT JOIN v2_tasks t ON t.id=a.task
    UNION ALL SELECT 'Recovery V'||version,replay_machine,target,key,suite,task,trial,passed,seconds,usage,loop_detected
          FROM budget_history WHERE outcome!='pending';

-- V3 evaluates existing code without changing any original run or trial.
CREATE TABLE v3_tasks(task TEXT PRIMARY KEY, suite TEXT, fingerprint TEXT, prompt TEXT, dimensions TEXT);
CREATE TABLE v3_grades(key TEXT PRIMARY KEY, task TEXT REFERENCES v3_tasks, graded_at TEXT,
    grader_host TEXT, image TEXT, score REAL CHECK(score BETWEEN 0 AND 100),
    ready INTEGER CHECK(ready IN (0,1)), flags TEXT, UNIQUE(key,task));
CREATE TABLE v3_sources(cohort TEXT, machine TEXT REFERENCES machines, target TEXT, source TEXT,
    task TEXT, trial INTEGER, original INTEGER CHECK(original IN (0,1)), key TEXT,
    PRIMARY KEY(cohort,machine,target,source,task,trial),
    FOREIGN KEY(key,task) REFERENCES v3_grades(key,task));
CREATE VIEW v3_history AS SELECT s.*, t.suite, g.score, g.ready,
    json_extract(g.flags,'$.functional') AS functional,
    json_extract(g.flags,'$.boundary') AS boundary,
    json_extract(g.flags,'$.malformed') AS malformed,
    json_extract(g.flags,'$.integrity') AS integrity_check,
    json_extract(g.flags,'$.resources') AS resources,
    g.graded_at,g.grader_host,g.image
    FROM v3_sources s JOIN v3_grades g USING(key,task) JOIN v3_tasks t USING(task);
CREATE VIEW v3_comparison AS SELECT cohort,machine,target,suite,count(*) AS matched,
    sum(original) AS previous_passes,sum(ready) AS ready,
    sum(original AND NOT ready) AS lost,sum(ready AND NOT original) AS gained,
    avg(score) AS mean_score FROM v3_history WHERE original IS NOT NULL
    GROUP BY cohort,machine,target,suite;

-- One campaign per directory, separate from historical replays.
CREATE TABLE agent_models(
    model TEXT PRIMARY KEY, machine TEXT NOT NULL, state TEXT NOT NULL,
    config TEXT, metadata TEXT, started TEXT);
CREATE TABLE agent_rounds(
    model TEXT REFERENCES agent_models, task TEXT REFERENCES v3_tasks,
    attempt INTEGER CHECK(attempt BETWEEN 1 AND 3), finished TEXT,
    passed INTEGER CHECK(passed IN (0,1)), elapsed REAL NOT NULL CHECK(elapsed>=0),
    tokens INTEGER, record TEXT NOT NULL, PRIMARY KEY(model,task,attempt));
CREATE VIEW agent_sessions AS
SELECT model,task,suite,count(*) AS rounds,min(CASE WHEN passed THEN attempt END) AS solved_at,
       sum(elapsed) AS seconds,CASE WHEN count(tokens)=count(*) THEN sum(tokens) END AS tokens,
       max(finished) AS latest, (count(*)=3 OR max(coalesce(passed,0))=1) AS closed
FROM agent_rounds JOIN v3_tasks USING(task) GROUP BY model,task;
CREATE VIEW agent_progress AS
SELECT model,count(*) AS finished,
       sum(solved_at=1 AND solved_at IS NOT NULL) AS first,
       sum(solved_at=2 AND solved_at IS NOT NULL) AS second,
       sum(solved_at=3 AND solved_at IS NOT NULL) AS third,
       count(solved_at) AS solved, sum(seconds) AS seconds,
       sum(seconds)/nullif(count(solved_at),0) AS seconds_per_solution
FROM agent_sessions WHERE closed GROUP BY model;
