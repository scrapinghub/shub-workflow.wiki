Previous Chapter: [Independent Agents and Role Separation](https://github.com/scrapinghub/shub-workflow/wiki/Independent-Agents-and-Role-Separation)

---

* [Introduction](https://github.com/scrapinghub/shub-workflow/wiki/Feeding-Spiders#introduction)
* [The spider side: receiving seeds](https://github.com/scrapinghub/shub-workflow/wiki/Feeding-Spiders#the-spider-side-receiving-seeds)
* [Slot naming](https://github.com/scrapinghub/shub-workflow/wiki/Feeding-Spiders#slot-naming)
* [The crawl manager side: reading seeds](https://github.com/scrapinghub/shub-workflow/wiki/Feeding-Spiders#the-crawl-manager-side-reading-seeds)
* [Per source configuration](https://github.com/scrapinghub/shub-workflow/wiki/Feeding-Spiders#per-source-configuration)
* [How many seeds per job](https://github.com/scrapinghub/shub-workflow/wiki/Feeding-Spiders#how-many-seeds-per-job)
* [The seeds of a failed job](https://github.com/scrapinghub/shub-workflow/wiki/Feeding-Spiders#the-seeds-of-a-failed-job)
* [Bootstrapping a crawl](https://github.com/scrapinghub/shub-workflow/wiki/Feeding-Spiders#bootstrapping-a-crawl)
* [Feeding spiders with batch files](https://github.com/scrapinghub/shub-workflow/wiki/Feeding-Spiders#feeding-spiders-with-batch-files)


## Introduction

In the independent agents architecture the spiders know nothing about the crawl frontier: a crawl manager reads the
seeds from the frontier and passes them to each spider job as an argument (see
[Who reads and who writes the frontier](https://github.com/scrapinghub/shub-workflow/wiki/Managing-Hubstorage-Crawl-Frontiers#who-reads-and-who-writes-the-frontier)).
This chapter describes both sides of that exchange — what the spider expects, and how the crawl manager provides
it — and the decisions it involves: how to name the frontier slots, how many seeds to give to each job, and what
happens to the seeds of a job that fails. It also covers the other way of feeding spiders: with a pointer to a batch
file.

We continue with the running example of
[Seeds instead of urls](https://github.com/scrapinghub/shub-workflow/wiki/Managing-Hubstorage-Crawl-Frontiers#seeds-instead-of-urls):
a site where articles are listed by tag and by author. There are two spiders, one that crawls tag listings and one
that crawls author pages, and two frontier slots, one for each kind of seed.


## The spider side: receiving seeds

A spider fed by a crawl manager receives a list of seeds, JSON encoded, in a single argument, and builds its start
requests from them:

```python
import json

from scrapy import Request, Spider


class MySiteBaseSpider(Spider):

    canonical_name = "mysite.com"   # the source, shared by all the spiders of the site

    # the kind of seeds this spider reads (it determines the frontier slot)
    seeds_source = ""
    # the item fields from where the consumer harvests new seeds
    seeds_fields = ("tags", "authors")

    def __init__(self, seeds="[]", *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.seeds = json.loads(seeds)

    def start_requests(self):
        for seed in self.seeds:
            yield self.make_seed_request(seed)

    def make_seed_request(self, seed: str) -> Request:
        raise NotImplementedError


class MySiteTagsSpider(MySiteBaseSpider):

    name = "mysite.com_tags"
    seeds_source = "tags"

    def make_seed_request(self, seed: str) -> Request:
        return Request(f"https://mysite.com/tag/{seed}", callback=self.parse_listing)

    def parse_listing(self, response):
        ...  # yield the articles, each one with its tags and authors, and follow the next pages


class MySiteAuthorsSpider(MySiteBaseSpider):

    name = "mysite.com_authors"
    seeds_source = "authors"

    def make_seed_request(self, seed: str) -> Request:
        return Request(f"https://mysite.com/author/{seed}", callback=self.parse_listing)

    def parse_listing(self, response):
        ...
```

Nothing in the spider refers to the frontier, the crawl manager or the workflow. It can be developed and tested
as any other spider, by passing some seeds from the command line:

```
$ scrapy crawl mysite.com_tags -a seeds='["python", "scraping"]'
```

The two class attributes `seeds_source` and `seeds_fields` are not used by the spider itself: they are metadata for
the workflow. The crawl manager uses `seeds_source` to know from which slot to read the seeds for this spider, and
the consumer uses `seeds_fields` to know which fields of the items carry new seeds, as we will see in the next
chapter. Keeping them in the spider class puts all the knowledge about a source in a single place. A base class can
validate them for every spider at import time (for example, in `__init_subclass__()`), so that a misconfigured
spider breaks every scrapy command immediately, instead of failing silently in production.


## Slot naming

A simple and robust convention is one slot per source and kind of seed: `<canonical name>_<seed field>`. In our
example, `mysite.com_tags` and `mysite.com_authors`. Both the crawl manager (reading) and the consumer (writing) compute
the slot name with the same function, which is usually defined in a module shared by the project scripts:

```python
def get_slotname(canonical_name: str, seeds_field: str) -> str:
    return f"{canonical_name}_{seeds_field}"
```

As the slot depends on the canonical name of the spider, and not on its name, all the spiders of the same source
share the same slots. A source can have a new spider (for example, a new version) that reads the same seeds as the
old one, without migrating the frontier.


## The crawl manager side: reading seeds

The crawl manager is a `GeneratorCrawlManager` whose generator reads the seeds of the target spider from its slot,
groups them into chunks, and yields one job per chunk. It runs one instance per spider, with the spider as command
line argument:

```python
import json
import logging

from hcf_backend.manager import HCFManager
from shub_workflow.crawl import GeneratorCrawlManager

from myproject.utils import get_slotname

LOGGER = logging.getLogger(__name__)


class CrawlManager(GeneratorCrawlManager):

    name = "crawlmanager"
    loop_mode = 60
    default_max_jobs = 4
    # scheduled automatically: adopt the jobs of the previous instance (see Keeping It Running)
    acquire_all_jobs = True
    dont_acquire_finished_jobs = True

    seeds_per_job = 100

    def __init__(self):
        super().__init__()
        self.hcf = HCFManager(self.project_settings["FRONTIER_NAME"], project_id=self.project_id)

    def get_owned_jobs(self, project_id=None, **kwargs):
        # own every job of the target spider, whoever scheduled it (see below)
        yield from self.get_jobs(project_id, spider=self.spider, **kwargs)

    def set_parameters_gen(self):
        spidercls = self.spider_loader.load(self.spider)
        canonical_name = self.get_canonical_spidername(self.spider)
        slot = get_slotname(canonical_name, spidercls.seeds_source)
        while True:
            seeds = []
            for batch in self.hcf.read(slot, self.seeds_per_job * self.max_running_jobs):
                seeds.extend(fp for fp, _ in batch["requests"])
                self.hcf.delete(slot, [batch["id"]])
            if not seeds:
                LOGGER.info(f"No more seeds in slot {slot}.")
                break
            for i in range(0, len(seeds), self.seeds_per_job):
                yield {"seeds": json.dumps(seeds[i: i + self.seeds_per_job])}
```

A few details are worth noticing:

- The generator is consumed lazily: on each loop the crawl manager only takes from it as many jobs as free running
  slots it has. So the frontier is read a little at a time, as the jobs can be scheduled, and the amount read on each
  turn (`seeds_per_job * max_running_jobs`) is roughly what fills the running jobs once.
- When the slot is empty, the generator ends. The crawl manager then waits for its running jobs to finish, and
  closes. This is not a problem, but a feature: it will be started again later (see
  [Keeping It Running](https://github.com/scrapinghub/shub-workflow/wiki/Keeping-It-Running)), and by then the
  consumer will have written new seeds.
- `get_owned_jobs()` is overridden to change which jobs the manager considers its own. By default, a manager owns
  the jobs it scheduled itself, matched by its flow id and its name (`PARENT_NAME`). The override widens that to
  **all the jobs of the target spider**, whoever scheduled them: a previous instance of the manager, but also a seed
  job started by hand, so they all count against the running jobs limit. At the same time it keeps the instances
  apart: all of them share the name `crawlmanager`, so with `acquire_all_jobs = True` alone (ownership by name), each
  instance would adopt the spider jobs of all the others.
- The seeds are deleted from the frontier as soon as they are read. We come back to this decision below.
- For many jobs per loop, the `AsyncSchedulerCrawlManagerMixin` (see
  [Scheduling jobs concurrently](https://github.com/scrapinghub/shub-workflow/wiki/Crawl-Managers#scheduling-jobs-concurrently))
  makes scheduling faster, with no change in the generator.


## Per source configuration

Different sources need different settings: seeds per job, running jobs, units. A common approach is a dictionary at
the top of the crawl manager module, with an entry per enabled spider, which also serves as the list of enabled
spiders:

```python
ENABLED_SPIDERS = {
    "mysite.com_tags": {"SEEDS_PER_JOB": 10, "RUNNING_JOBS": 4},
    "mysite.com_authors": {"SEEDS_PER_JOB": 100, "RUNNING_JOBS": None, "UNITS": 2},
}


class CrawlManager(GeneratorCrawlManager):
    ...

    @property
    def seeds_per_job(self) -> int:
        return ENABLED_SPIDERS[self.spider]["SEEDS_PER_JOB"]

    @property
    def max_running_jobs(self) -> int:
        running_jobs = ENABLED_SPIDERS[self.spider]["RUNNING_JOBS"]
        if running_jobs is None:
            # read it from the ScrapyCloud project settings, so it can be changed without a deploy
            settings = self.get_sc_project_settings()
            running_jobs = int(settings.get(f"{self.spider.upper()}_RUNNING_JOBS", 1))
        return running_jobs
```

Values that change often — the number of running jobs is the typical one — are better read from the ScrapyCloud
project settings, as above: they can be changed from the dashboard, and the running manager picks the new value on
its next loop, with no deploy at all. Setting it to `0` pauses a source. As `max_running_jobs` is a property, it
can also implement more elaborate policies, which are described in
[Keeping It Running](https://github.com/scrapinghub/shub-workflow/wiki/Keeping-It-Running).


## How many seeds per job

The number of seeds per job determines the duration of the jobs, and it is the first parameter to tune for a new
source. Both extremes are harmful:

- **Too short jobs** waste resources in job startup, flood the project with jobs, and, if the spider is broken, burn
  through thousands of seeds in minutes without extracting anything. A rule of thumb is that a job should last at
  least several minutes.
- **Too long jobs** delay everything downstream. The consumer only reads finished jobs, so the items of a job, and
  the new seeds they carry, reach the workflow only when the job finishes. The monitors also only see the stats of
  finished jobs. And a long job that fails loses more work.

A spider whose seeds lead to very different amounts of work (a tag with ten articles, a tag with ten thousand) can
cap its own duration with a Scrapy close setting, like `CLOSESPIDER_ITEMCOUNT` or `CLOSESPIDER_TIMEOUT`, passed in
the job settings. Notice, however, that the unvisited part of a seed is then lost.


## The seeds of a failed job

In the crawl manager above, the seeds are deleted from the frontier when they are read, before their job even
starts. If the job then fails, its seeds are not in the frontier anymore. And because of the fingerprint memory of
the frontier, the consumer cannot simply write them again: the slot would discard them as already seen.

This is a deliberate trade-off. Deleting on read keeps the crawl manager simple and stateless: there is no need to
track which seeds are in which job, and no risk of scheduling the same seeds twice after a restart. In return, a
failed job loses its seeds. In a self-feeding crawl, where every seed is discovered from many listings, the loss of
a small fraction of seeds is often irrelevant. When it is not, the seeds are still in the arguments of the failed
job, and there are several ways to recover them:

- **Retry the job.** `GeneratorCrawlManager` retries failed jobs with the same arguments, seeds included, when
  `MAX_RETRIES` is set (see
  [Retries](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-D:-Crawl-Manager-Classes#retries)). This is
  the simplest option when failures are transient.
- **Write them into a retry slot.** In `bad_outcome_hook()`, write the seeds of the failed job into a separate slot
  (for example, `<slot>_retry`) that the generator reads before the main one. A different slot has its own
  fingerprint memory, so the seeds are accepted.

Both rely on the hooks of the crawl manager, so they only recover the failures that a crawl manager sees. A job
that is still running when its manager is replaced by a new instance is adopted by the new one (job acquisition),
which then sees its outcome. But a job that finishes while no manager is running is not seen at all, if the manager
doesn't acquire finished jobs.


## Bootstrapping a crawl

A self-feeding crawl needs some initial seeds. There are several ways to put them in the frontier:

- **By hand**, with the frontier tool (see
  [Inspecting and handling a frontier by hand](https://github.com/scrapinghub/shub-workflow/wiki/Managing-Hubstorage-Crawl-Frontiers#inspecting-and-handling-a-frontier-by-hand)):
  `frontier_tool.py mysite.com_tags -a python -a scraping`.
- **With a seed job**: the same spider, run once with some seeds passed by command line, or with a mode in which it
  starts from the home page. Its items carry seeds, and the consumer writes them into the frontier as for any other
  job. This is also the way to restart a crawl after deleting its slot.
- **With a seeder spider**, a spider that runs periodically and whose only purpose is to discover seeds, for
  example from a sitemap or from a "what's new" page.
- **With seeds generated outside the crawl**, for example a range of numeric ids, added with a custom command of the
  frontier tool. If no spider harvests that kind of seed (its field is not in any `seeds_fields`), the slot is never
  replenished: it is a fixed list of work that drains once.


## Feeding spiders with batch files

Seeds in a spider argument fit when each seed is short and leads to a lot of work. When each job needs a large
amount of input — thousands of urls to download, records to enrich —, the input is better passed as a **batch
file**: the crawl manager passes the path of a file in S3 or GCS, and the spider reads its input from it. The
typical case is a downloader spider, which downloads the media files of the items that went through the processing
chain.

Batch files come from a folder that works as a queue, like the output folder of an issuer. The crawl manager
**claims** a file by moving it into a processing folder before scheduling the job that will read it:

```python
import os

from shub_workflow.crawl import GeneratorCrawlManager


class DownloaderCrawlManager(GeneratorCrawlManager):

    name = "downloader_crawlmanager"
    loop_mode = 60
    default_max_jobs = 8
    spider = "downloader"
    acquire_all_jobs = True
    dont_acquire_finished_jobs = True

    input_folder = "gs://mybucket/download_queue"
    processing_folder = "gs://mybucket/downloading"

    def set_parameters_gen(self):
        for fname in self.fshelper.list_path(os.path.join(self.input_folder, "")):
            dest = os.path.join(self.processing_folder, os.path.basename(fname))
            self.fshelper.mv_file(fname, dest)    # the move is the claim
            yield {"input_batch_file": dest}
```

The move is what prevents the same file from being scheduled twice, even after a restart: once moved, the file is
not in the input folder anymore. A batch claimed by a job that later fails stays in the processing folder, from where
it can be moved back to the queue. And, as warned in
[Deferring jobs](https://github.com/scrapinghub/shub-workflow/wiki/Crawl-Managers#deferring-jobs), a job that claims
its input must not be deferred after the claim: decide whether a job can be scheduled before moving the file.

When a single downloader manager serves many sources, taking the batches in the order they are listed would let
the source with the biggest backlog monopolize the downloads. Rotating over the sources, one batch per source per
turn, gives each one an even share:

```python
from itertools import cycle

ENABLED_SOURCES = ("mysite.com", "othersite.com")


class DownloaderCrawlManager(GeneratorCrawlManager):
    ...

    def set_parameters_gen(self):
        exhausted = set()
        for source in cycle(ENABLED_SOURCES):
            if len(exhausted) == len(ENABLED_SOURCES):
                break
            for fname in self.fshelper.list_path(os.path.join(self.input_folder, f"{source}_")):
                dest = os.path.join(self.processing_folder, os.path.basename(fname))
                self.fshelper.mv_file(fname, dest)
                yield {"input_batch_file": dest}
                exhausted.discard(source)
                break
            else:
                exhausted.add(source)
```

The batch files start with the source name, as the issuers write them (see
[Batches, slots and filenames](https://github.com/scrapinghub/shub-workflow/wiki/Issuers#batches-slots-and-filenames)),
so the listing by prefix selects the batches of one source.


---

Next Chapter: [Closing the Loop](https://github.com/scrapinghub/shub-workflow/wiki/Closing-the-Loop)
