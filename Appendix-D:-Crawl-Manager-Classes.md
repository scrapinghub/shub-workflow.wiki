
Previous Chapter: [Appendix C: Workflow Manager](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-C:-Workflow-Manager)

---

* [Introduction](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-D:-Crawl-Manager-Classes#introduction)
* [Class hierarchy](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-D:-Crawl-Manager-Classes#class-hierarchy)
* [CrawlManager](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-D:-Crawl-Manager-Classes#crawlmanager)
* [PeriodicCrawlManager](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-D:-Crawl-Manager-Classes#periodiccrawlmanager)
* [GeneratorCrawlManager](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-D:-Crawl-Manager-Classes#generatorcrawlmanager)
* [AsyncSchedulerCrawlManagerMixin](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-D:-Crawl-Manager-Classes#asyncschedulercrawlmanagermixin)
* [HCFSeedsCrawlManager](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-D:-Crawl-Manager-Classes#hcfseedscrawlmanager)
* [Parameter types](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-D:-Crawl-Manager-Classes#parameter-types)
* [Writing and running a crawl manager](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-D:-Crawl-Manager-Classes#writing-and-running-a-crawl-manager)


## Introduction

A **crawl manager** schedules spider jobs on Scrapy Cloud and reacts to their outcomes. The classes
live in
[`shub_workflow/crawl.py`](https://github.com/scrapinghub/shub-workflow/blob/master/shub_workflow/crawl.py)
and build on `WorkFlowManager` — documented in
[Appendix C: Workflow Manager](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-C:-Workflow-Manager)
— which provides the name / flow-id / owned-jobs / resume machinery they all rely on.

This appendix is the **complete reference** for the crawl manager classes. For a gentler, example-led
introduction read the
[Crawl Managers](https://github.com/scrapinghub/shub-workflow/wiki/Crawl-Managers) tutorial chapter
first.

Pick the class by how jobs are produced:

| Class | Schedules |
| --- | --- |
| `CrawlManager` | **one** spider job; if looping, exits when it finishes (inheriting its close reason). |
| `PeriodicCrawlManager` | the **same** spider job again and again — reschedules after each finish. Runs forever. |
| `GeneratorCrawlManager` | a **stream** of jobs whose arguments come from a generator you write; stops when the generator is exhausted and all jobs finished. **The one you'll use most.** |
| `AsyncSchedulerCrawlManagerMixin` | mixed into a `GeneratorCrawlManager` to schedule each cycle's jobs **concurrently** (asyncio). |
| `HCFSeedsCrawlManager` | a ready-made `GeneratorCrawlManager` that feeds one spider with **seeds read from its crawl frontier slot** (in `shub_workflow/utils/hcf.py`). |

## Class hierarchy

```
WorkFlowManager                      (Appendix C — name + flow id, owned-jobs tracking, resume)
      ▲
CrawlManager                         schedule one spider, check running jobs, outcome hooks
      ▲
      ├── PeriodicCrawlManager       reschedule the same job forever
      └── GeneratorCrawlManager      schedule from set_parameters_gen(), with dedup + retries
                ▲
                ├── HCFSeedsCrawlManager            feed a spider with seeds from its frontier slot
                │                                   (shub_workflow/utils/hcf.py)
                └── (mix in for concurrent scheduling)
                    AsyncSchedulerCrawlManagerMixin
```

All of them are also `SpiderStatsAggregatorMixin` (via `CrawlManager`), so finished spider stats are
aggregated into the manager's own stats automatically.

## CrawlManager

Schedules a **single** spider job. With `loop_mode` set it stays alive checking that job each cycle
and shuts down when it finishes, adopting the job's close reason. Source:
[`crawl.py`](https://github.com/scrapinghub/shub-workflow/blob/master/shub_workflow/crawl.py).

### Class attributes

| Attribute | Default | Meaning |
| --- | --- | --- |
| `spider` | `None` | target spider. If unset, a positional `spider` CLI arg is required; if set, that arg disappears. |
| `running_jobs_reverse_check` | `False` | check running jobs newest-first when `True` (matters for throttling logic that wants the most recent job). |

(Plus all the [WorkFlowManager](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-C:-Workflow-Manager)
attributes — `name`, `default_max_jobs`, `flow_id_required`, …)

### CLI arguments added

Positional **`spider`** (only when the `spider` attribute is unset), **`--spider-args`** (JSON dict),
**`--job-settings`** (JSON dict), **`--units`** (int).

### Methods & hooks

| Method | Purpose |
| --- | --- |
| `schedule_spider_with_jobargs(job_args_override=None, spider=None)` | schedule one spider job, merging `--spider-args`, the override, and job settings; records it as running. |
| `get_job_settings(override=None)` | the `--job-settings` dict merged with an optional override. |
| `check_running_jobs()` | poll tracked jobs; for each finished one call `finished_metadata_hook` then `bad_outcome_hook` **or** `finished_ok_hook`, and aggregate its stats. |
| `get_running_jobs()` | a copy of the jobs the manager tracks as running, `{jobkey: (spider, job_args_override)}`: the ones it scheduled plus the ones acquired on resume. Unlike the spider-name based helpers, it tells apart jobs of the same spider by their arguments (`job_args_override["spider_args"]`). |
| `workflow_loop()` | one cycle: check running jobs; if none running, schedule the spider. |
| `running_job_hook(jobkey)` | *override* — react to a still-running job (only the key is passed, to stay cheap). |
| `finished_metadata_hook(jobkey, metadata)` | *override* — react to any finished job from its metadata. |
| `bad_outcome_hook(spider, outcome, job_args_override, jobkey)` | *override* — react to a failed outcome. Base sets the manager's close reason to the outcome. |
| `finished_ok_hook(spider, outcome, job_args_override, jobkey)` | *override* — react to a successful finish. Exactly one of bad/ok hook fires per job. |

Set `loop_mode` (class attr or `--loop-mode`) to keep it alive; with `loop_mode = 0` it schedules
once and exits.

## PeriodicCrawlManager

A `CrawlManager` that **reschedules the same job** with the same parameters after each one finishes,
forever. Requires `loop_mode`. It neutralizes the base `bad_outcome_hook` (a failed job doesn't stop
it) and doesn't finish itself on a child's completion. Override the hooks for custom reactions.

## GeneratorCrawlManager

The workhorse. Schedules a **stream** of jobs whose arguments come from the generator you implement,
respecting `max_running_jobs`, until the generator is exhausted and all jobs have finished. Source:
[`crawl.py`](https://github.com/scrapinghub/shub-workflow/blob/master/shub_workflow/crawl.py).

You **must** override `set_parameters_gen()` — a generator yielding one dict per job to schedule.
Each dict is spider arguments (`{arg: value}`); recognized **Scrapy Cloud** keys are pulled out and
handled specially: `spider` (override the target per job), `units`, `tags`, `job_settings`,
`project_id` (cross-project scheduling). Everything else becomes the job's spider args.

```python
class CrawlManager(GeneratorCrawlManager):
    name = "crawl"
    loop_mode = 120
    default_max_jobs = 4
    spider = "example_spider"        # default; a yielded "spider" key overrides per job

    def set_parameters_gen(self):
        for input_file in list_folder("s3://bucket/inputs"):
            yield {"input_file": input_file}     # → spider arg input_file=<...>
```

If `spider` is unset (`None`) every yielded dict must include a `spider` key; set it to a default to
make that optional, or to `""` to always require it explicitly.

### Behavior & helpers

| Concern | Detail |
| --- | --- |
| **Per-cycle scheduling** | `workflow_loop()` checks running jobs, then schedules up to `max_running_jobs − running` new jobs from the generator. |
| **De-duplication** | each job's `(spider, spider_args)` hashes to a unique id kept in a bloom filter (`create_dupe_filter()`, override to change capacity/error rate); a dict producing an already-seen id is **skipped**. So re-yielding identical params won't reschedule. |
| **Out-of-band jobs** | `add_job(spider, job_args_override)` queues an extra job ahead of the generator (used by the retry logic). |
| **Delayed jobs** | override `can_schedule_job_with_params(params) -> bool`; returning `False` defers a job to a delayed queue, retried in later cycles (e.g. per-domain concurrency limits). |
| **Sequencing** | each scheduled job gets a `JOBSEQ=` tag; retries get `.rN` suffixes. |
| **Limiting jobs by their arguments** | to cap how many jobs of one *kind* run at once (same spider, told apart by an argument), check `get_running_jobs()` in the generator, **before** taking the input that yields the next job. Two traps. First, each cycle generates all its parameters **before** scheduling any of them, so a job yielded earlier in the same cycle is not running yet: also keep a flag set at yield time and reset it in `workflow_loop()`. Second, `can_schedule_job_with_params()` only runs **after** the generator has yielded, so if yielding claims an input (for example, moves a file to a processing folder), deferring that job leaves the input claimed but not processed. |

### Retries

Built into `bad_outcome_hook`. Set `MAX_RETRIES` (default `0` = no retries). On a failed outcome
other than `cancelled`, while under `MAX_RETRIES`, the job is re-added (via `add_job`) with a
`retry_num` spider arg and a `RETRIED_FROM=` tag. Customize per-retry changes by overriding
`get_retry_override(spider, outcome, job_args_override, jobkey) -> JobParams` (return extra
`spider_args`/`job_settings`/`tags`/etc.); raise `StopRetry` from it to abort retrying a given job.
Or override `bad_outcome_hook` entirely for bespoke logic (call `add_job(...)` to requeue).

## AsyncSchedulerCrawlManagerMixin

Mix it **in front of** a `GeneratorCrawlManager` to schedule each cycle's jobs **concurrently**
(`asyncio.gather`) instead of one-by-one — valuable when a cycle schedules many jobs and scheduling
latency dominates.

```python
class CrawlManager(AsyncSchedulerCrawlManagerMixin, GeneratorCrawlManager):
    name = "crawl"
    loop_mode = 30
    spider = "example_spider"

    def set_parameters_gen(self):
        ...
```

It overrides `workflow_loop` and `schedule_spider_with_jobargs` to be coroutines. Because `run()` is
now async, the entry point must use `asyncio.run(script.run())` (see below). `set_parameters_gen()`
itself stays an ordinary (synchronous) generator.

## HCFSeedsCrawlManager

A `GeneratorCrawlManager` that implements the seeds crawl manager pattern: it runs one instance per
spider, reads the seed batches of the spider's frontier slot (deleting them as it reads them),
schedules one job per chunk of `SEEDS_PER_JOB` seeds, and ends when the slot is empty. It lives in
[`shub_workflow/utils/hcf.py`](https://github.com/scrapinghub/shub-workflow/blob/master/shub_workflow/utils/hcf.py)
and requires the `with-hcf-backend` extra.

- **Configuration:** the `ENABLED_SPIDERS` class attribute, a mapping of spider name to
  `SeedsSpiderConfig` (`RUNNING_JOBS`, `SEEDS_PER_JOB`, `SC_UNITS`; a `TypedDict` you can extend). A
  `RUNNING_JOBS` of `None` reads the `<SPIDER>_RUNNING_JOBS` project setting on every loop. Starting it
  for a spider not in the dict is an argument error.
- **Job ownership:** `acquire_all_jobs = True` and `dont_acquire_finished_jobs = True`, with
  `get_owned_jobs()` narrowed to the target spider, as fits a manager scheduled automatically.
- **Split slots:** `SLOT_SPLITS` (source → number of slots) makes it read `<slot>`, `<slot>_1`, ... in
  rotation.
- **One slot, one enabled spider:** it refuses to start if a slot of its spider is also a slot of
  another enabled spider (`check_shared_slots()`).
- **Stats:** `hcf/batches/<slot>/read` and `hcf/seeds/<slot>/filtered`.

The full list of attributes and hooks (`filter_out_seed()`, `process_seeds()`, `build_schedule_args()`,
`on_empty_frontier()`, ...) and a usage example are in
[The ready-made seeds crawl manager](https://github.com/scrapinghub/shub-workflow/wiki/Feeding-Spiders#the-ready-made-seeds-crawl-manager).

## Parameter types

From [`crawl.py`](https://github.com/scrapinghub/shub-workflow/blob/master/shub_workflow/crawl.py):

- `JobParams` (TypedDict): `units`, `tags`, `job_settings`, `project_id`, `spider_args` — the
  per-job overrides passed around the hooks.
- `FullJobParams` = `JobParams` + `spider` — what `add_job()` and the internal scheduler use.
- `ScheduleArgs` = the raw dict your `set_parameters_gen()` yields (flat spider args plus any
  recognized SC keys).

## Writing and running a crawl manager

A generator crawl manager and its entry point:

```python
import logging
from shub_workflow.crawl import GeneratorCrawlManager


class CrawlManager(GeneratorCrawlManager):

    name = "crawl"
    loop_mode = 60          # seconds between cycles; required for periodic/generator managers
    default_max_jobs = 4    # at most 4 spider jobs running at once
    spider = "example_spider"

    @property
    def description(self):
        return "Schedule example_spider for each input."

    def set_parameters_gen(self):
        for n in range(10):
            yield {"page": n}          # → spider arg page=<n>


if __name__ == "__main__":
    from shub_workflow.utils import get_kumo_loglevel

    logging.basicConfig(format="%(asctime)s %(name)s [%(levelname)s]: %(message)s", level=get_kumo_loglevel())
    CrawlManager().run()
```

For an `AsyncSchedulerCrawlManagerMixin` manager the last line is `asyncio.run(CrawlManager().run())`
instead. As with any shub-workflow script, register the file in your project's `setup.py` so it can
be deployed and invoked on Scrapy Cloud as `py:crawlmanager.py`; deployment itself is out of scope
here.

---

Next Chapter: [Appendix E: Graph Manager Classes](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-E:-Graph-Manager-Classes)
