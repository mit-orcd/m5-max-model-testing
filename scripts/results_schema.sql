PRAGMA user_version = 1;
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
