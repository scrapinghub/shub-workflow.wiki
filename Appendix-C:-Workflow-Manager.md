
Previous Chapter: [Appendix B: Script Classes](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-B:-Script-Classes)

---

* [Introduction](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-C:-Workflow-Manager#introduction)
* [Class hierarchy](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-C:-Workflow-Manager#class-hierarchy)
* [WorkFlowManager](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-C:-Workflow-Manager#workflowmanager)
* [The owned-jobs model](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-C:-Workflow-Manager#the-owned-jobs-model)
* [CachedFinishedJobsMixin](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-C:-Workflow-Manager#cachedfinishedjobsmixin)


## Introduction

A **workflow manager** is a long-running script that schedules and supervises a set of related jobs
on Scrapy Cloud, tracking the ones it owns across restarts. `WorkFlowManager`
([`shub_workflow/base.py`](https://github.com/scrapinghub/shub-workflow/blob/master/shub_workflow/base.py))
is the base class for that role — it is a `BaseLoopScript` (see
[Appendix B: Script Classes](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-B:-Script-Classes))
plus the name / flow-id / owned-jobs / resume machinery.

You don't usually subclass `WorkFlowManager` directly; you subclass one of its specializations:

- the **crawl managers** —
  [Appendix D: Crawl Manager Classes](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-D:-Crawl-Manager-Classes);
- the **graph manager** —
  [Appendix E: Graph Manager Classes](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-E:-Graph-Manager-Classes).

This appendix documents the shared layer those classes inherit. For an example-led introduction to workflow identity,
owned jobs, resuming and acquiring, read the [Workflow Fundamentals](https://github.com/scrapinghub/shub-workflow/wiki/Workflow-Fundamentals) tutorial chapter first.

## Class hierarchy

```
BaseLoopScript                       (Appendix B)
      ▲
WorkFlowManager                      name + flow id, owned-jobs tracking, resume, failed outcomes
      ▲
      ├── CrawlManager  → …          (Appendix D)
      └── GraphManager               (Appendix E)
```

## WorkFlowManager

A manager **must have a name** and runs **inside a flow id** (`flow_id_required = True`). The name +
flow id are how it recognizes the jobs it owns (children are tagged `FLOW_ID=…` / `PARENT_NAME=…`),
which is what makes resuming and `get_owned_jobs()` work.

### Class attributes

| Attribute | Default | Meaning |
| --- | --- | --- |
| `name` | `""` | **required** — set it here, or pass it as the first positional CLI arg. Distinct managers in one workflow must have distinct names. |
| `default_max_jobs` | `1000` | default for `--max-running-jobs`; the cap on simultaneously-running children. |
| `flow_id_required` | `True` | a flow id is mandatory (auto-generated if not supplied). |
| `acquire_all_jobs` | `False` | if `True`, acquire owned jobs regardless of flow id. Required by managers that are scheduled automatically, as those never resume (pair with `dont_acquire_finished_jobs`, or override `get_finished_owned_jobs()`). |
| `dont_acquire_finished_jobs` | `False` | if `True`, don't pull finished children when resuming. |
| `base_failed_outcomes` | see below | outcomes treated as failures (subclasses route these to a failure hook). |

`base_failed_outcomes = ("failed", "killed by oom", "cancelled", "cancel_timeout",
"memusage_exceeded", "diskusage_exceeded", "cancelled (stalled)")`. At runtime they're copied into
the mutable list `self.failed_outcomes`, which you may extend (e.g. in `__init__`).

### CLI arguments added

Positional **`name`** (only when the `name` attribute is unset), and **`--max-running-jobs`**
(default `default_max_jobs`). Plus everything from `BaseLoopScript` (`--loop-mode`,
`--max-running-time`) and `BaseScript` (`--project-id`, `--flow-id`, `--children-tag`, `-g`/`-v`).

### Key methods

| Method | Purpose |
| --- | --- |
| `max_running_jobs` (property) | the active cap (`--max-running-jobs`); override for a dynamic cap. |
| `get_owned_jobs(project_id=None, **kwargs)` | iterate this manager's children (by flow id + `PARENT_NAME`); `state=[...]` required. |
| `get_finished_owned_jobs(...)` | owned jobs in `finished` state. |
| `wait_for(job_keys, interval=60, timeout=inf, heartbeat=None)` | block until the given jobs stop running. |
| `resume_workflow()` / `resume_running_job_hook(job)` / `resume_finished_job_hook(job)` | re-attach to children on restart; override the hooks to rebuild state. |
| `generate_flow_id()` | how an auto flow id is produced (uuid4 by default). |

## The owned-jobs model

Every job a manager schedules is tagged with the manager's `FLOW_ID=<id>` and `PARENT_NAME=<name>`.
`get_owned_jobs()` filters by exactly those tags, so a manager only ever sees its own children — even
when many managers (or workflow instances) run in the same project. When it acquires them it replays
running children through `resume_running_job_hook()` and finished ones through
`resume_finished_job_hook()`, letting a subclass rebuild its in-memory state and continue where it
left off. This is why a consistent **name** and **flow id** matter, and why distinct managers in one
workflow must have distinct names.

There are two different ways that acquisition is triggered on start, and they are easy to confuse:

- **Resume** — the manager finds a previous **finished** job with the same name *and* the same flow id,
  and continues it (its read-only `is_resumed` property becomes `True`, and it inherits that job's
  `key=value` tags). This only happens when the flow id was *not* autogenerated, i.e. when it came from
  `--flow-id` or from the job's own tags, which in practice means a **manually rescheduled or cloned
  job**. A fresh flow id can never match a previous job, so no resume check is even attempted for it.
- **`acquire_all_jobs = True`** — the manager unconditionally adopts whatever children are still
  running, matching on `PARENT_NAME=<name>` alone. This is the mechanism for a manager that is
  **scheduled automatically** (by a scheduler, a cron job, a periodic job): such a manager always gets a
  new flow id, so without this flag it starts blind and schedules new children next to the ones a
  previous instance left running. Set this flag rather than trying to force a resume: `is_resumed` can't
  be assigned, as it belongs to the resume detection. Note that the match is by name only: if several
  instances of the same manager class run against different targets, override `get_owned_jobs()` to
  narrow it further (e.g. by target spider), or they will adopt each other's children.

## CachedFinishedJobsMixin

`CachedFinishedJobsMixin`
([`base.py`](https://github.com/scrapinghub/shub-workflow/blob/master/shub_workflow/base.py)) is an
optional mixin for managers that check the finish state of many children frequently. It caches
finished owned jobs (refreshed once per loop) and serves `is_finished()` from that cache, avoiding a
per-job API call each cycle. Mix it in front of a workflow/crawl manager when the per-cycle
`is_finished()` calls become a bottleneck.

---

Next Chapter: [Appendix D: Crawl Manager Classes](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-D:-Crawl-Manager-Classes)
