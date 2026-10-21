Previous Chapter: [Graph Managers](https://github.com/scrapinghub/shub-workflow/wiki/Graph-Managers)

---

* [Why a crawl frontier](https://github.com/scrapinghub/shub-workflow/wiki/Managing-Hubstorage-Crawl-Frontiers#why-a-crawl-frontier)
* [The Hubstorage Crawl Frontier](https://github.com/scrapinghub/shub-workflow/wiki/Managing-Hubstorage-Crawl-Frontiers#the-hubstorage-crawl-frontier)
* [Reading and writing a frontier](https://github.com/scrapinghub/shub-workflow/wiki/Managing-Hubstorage-Crawl-Frontiers#reading-and-writing-a-frontier)
* [Inspecting and handling a frontier by hand](https://github.com/scrapinghub/shub-workflow/wiki/Managing-Hubstorage-Crawl-Frontiers#inspecting-and-handling-a-frontier-by-hand)
* [Who reads and who writes the frontier](https://github.com/scrapinghub/shub-workflow/wiki/Managing-Hubstorage-Crawl-Frontiers#who-reads-and-who-writes-the-frontier)
* [Seeds instead of urls](https://github.com/scrapinghub/shub-workflow/wiki/Managing-Hubstorage-Crawl-Frontiers#seeds-instead-of-urls)
* [Other frontiers](https://github.com/scrapinghub/shub-workflow/wiki/Managing-Hubstorage-Crawl-Frontiers#other-frontiers)


## Why a crawl frontier

For big crawls, a single spider job is usually problematic. If the spider is stopped for any reason, you have to
recrawl from zero, thus losing time and resources. If you are reading this documentation, I don't have to explain
all the pain that stops mean with huge crawls when you run a single job crawl: you are here most probably because
you are searching for a better approach for your project.

A **crawl frontier** is a store of pending work — requests, or anything from which requests can be built — that
can be filled and consumed progressively by different processes. With a frontier, a big crawl stops being a single
huge job and becomes many smaller jobs, each one taking its share of the pending work. A stopped job only loses its
own share; the rest of the work remains in the frontier, waiting for the next job. And the number of jobs working
in parallel becomes a matter of configuration.

ScrapyCloud provides a native crawl frontier, the **Hubstorage Crawl Frontier** (HCF). This chapter describes its
features, how to handle it from shub-workflow based projects, and the two very different ways in which it can be
integrated in a workflow.


## The Hubstorage Crawl Frontier

Each ScrapyCloud project has its own HCF space, separated from the rest. It is organized in three levels:

- **Frontiers**, identified by name. A project usually needs only one.
- **Slots** within a frontier, identified by name. They are created on the fly, the first time something is
  written to them. A slot is a queue on its own: each slot is read and written independently of the others.
- **Batches** within a slot. Writers add requests to a slot, and they are stored grouped in batches (of up to
  `100` requests). Readers read whole batches.

Each request stored in a slot has two fields: a **fingerprint** (`fp`), a string that identifies it, and optional
**qdata**, a dict with additional data. In a classic Scrapy integration, the fingerprint is computed from the request
and the qdata holds the information needed to rebuild it. But the fingerprint can be any string. As we will see,
it is often the piece of data itself.

The HCF has a few properties that every design built on it must take into account:

- **Fingerprint deduplication, with memory.** A slot discards any request whose fingerprint it has already
  received, **even after the batch that contained it was read and deleted**. So the same fingerprint is processed
  once per slot. Adding again a fingerprint that was already consumed is a silent no-op, and the only way to reset
  that memory is to delete the slot.
- **Reading does not remove.** Reading returns batches, which remain in the slot until their ids are explicitly
  deleted. A reader that reads a batch and stops before deleting it will read it again next time.
- **A single writer per slot.** Only one process at a time may write to a given slot. This limitation provides
  increased performance to the HCF, but it is one of the main constraints when designing a workflow: different
  processes may write to different slots in parallel, but never to the same one.


## Reading and writing a frontier

The HCF is accessible through the ScrapyCloud client, and more conveniently through the
[`hcf-backend`](https://github.com/scrapinghub/hcf-backend) package, which shub-workflow installs with the
`with-hcf-backend` extra:

```
pip install shub-workflow[with-hcf-backend]
```

Its `HCFManager` class handles a frontier, with retries for the transient errors of the HCF API:

```python
from hcf_backend.manager import HCFManager

hcf = HCFManager("myfrontier", project_id=123456)

# writing: add the requests, then flush them into the slot
for author in ("john-doe", "jane-roe"):
    hcf.add_request("mysite.com_authors", {"fp": author, "qdata": {}})
hcf.flush("mysite.com_authors")

# reading: read batches (here, at least 100 requests), process, delete
for batch in hcf.read("mysite.com_authors", 100):
    for fp, qdata in batch["requests"]:
        ...
    hcf.delete("mysite.com_authors", [batch["id"]])
```

`hcf_backend.manager` logs routine frontier operations, which can be quite verbose. You may want to raise its log
level in the root `__init__.py` file of your project package:

```python
import logging

logging.getLogger("hcf_backend.manager").setLevel(logging.ERROR)
```


## Inspecting and handling a frontier by hand

During development and operation, you will often need to look into a frontier, or to fix its contents by hand:
which slots exist, how many requests a slot has, adding a few seeds for bootstrapping a crawl, moving the
contents of a slot into another, deleting a slot in order to recrawl from scratch. The standalone script
`FrontierTool`, from
[`shub_workflow/utils/hcf.py`](https://github.com/scrapinghub/shub-workflow/blob/master/shub_workflow/utils/hcf.py),
does all that. It can run as is:

```
$ python -m shub_workflow.utils.hcf --frontier myfrontier --list
$ python -m shub_workflow.utils.hcf --frontier myfrontier mysite.com_authors --count
$ python -m shub_workflow.utils.hcf --frontier myfrontier mysite.com_authors          # dump the first seeds
$ python -m shub_workflow.utils.hcf --frontier myfrontier mysite.com_authors -a john-doe -a jane-roe
$ python -m shub_workflow.utils.hcf --frontier myfrontier mysite.com_authors --move mysite.com_authors_old
$ python -m shub_workflow.utils.hcf --frontier myfrontier mysite.com_authors --delete-slot
```

In order to have it available in ScrapyCloud too, add a script to your project that subclasses it and sets the
frontier name:

```python
# scripts/frontier_tool.py
import logging

from shub_workflow.utils.hcf import FrontierTool


class MyFrontierTool(FrontierTool):
    frontier_name = "myfrontier"


if __name__ == "__main__":
    from shub_workflow.utils import get_kumo_loglevel

    logging.basicConfig(format="%(asctime)s %(name)s [%(levelname)s]: %(message)s", level=get_kumo_loglevel())
    MyFrontierTool().run()
```

The subclass is also the place for project specific commands: add the option in `add_argparser_options()`, handle
it in `run()`, and call `super().run()` for the rest. Remember the single writer rule: don't add or move seeds by
hand into a slot while another process is writing to it.

> **💡 Claude assistance.** shub-workflow ships a [Claude Code](https://claude.com/claude-code)
> plugin, [`shub-workflow-toolkit`](https://github.com/scrapinghub/shub-workflow/tree/master/plugins/shub-workflow-toolkit),
> whose `shub-workflow-hcf` skill teaches Claude how to run and extend the frontier tool, and how to read and write
> seeds from crawl managers and consumers. Install it as described in the
> [repository README](https://github.com/scrapinghub/shub-workflow#claude-code-plugin) and Claude will be able to
> assist you.


## Who reads and who writes the frontier

A frontier needs somebody that writes into it (a **producer**) and somebody that reads from it (a **consumer** of
the frontier). There are two very different ways of distributing these roles in a workflow.

**The spiders handle the frontier.** This is the classic approach: the spiders themselves read their requests from
the frontier, and write into it the new requests they discover, as transparently as possible, through
[Frontera](https://github.com/scrapinghub/frontera), its HCF backend
[`hcf-backend`](https://github.com/scrapinghub/hcf-backend) and the Scrapy scheduler
[`scrapy-frontera`](https://github.com/scrapinghub/scrapy-frontera). The workflow components around the spiders —
typically a graph manager coordinating producer spiders and crawl managers of consumer spiders — only pass
configuration to them. It works well for small projects, and it is still used in many of them. But the
spider becomes the place where the whole frontier logic lives: slot assignment, producer and consumer settings,
which callbacks send requests to the frontier and which don't. Spiders become harder to write and to maintain, the
single writer rule forces the number of slots, and with them the number of parallel jobs, to be designed in
advance, and transparently replacing the Scrapy scheduler by the frontier has always had limitations in some use
cases. This approach is described in the legacy chapters
[Managing Hubstorage Crawl Frontiers with Frontera](https://github.com/scrapinghub/shub-workflow/wiki/Managing-Hubstorage-Crawl-Frontiers-with-Frontera)
and [Graph Managers with Frontera](https://github.com/scrapinghub/shub-workflow/wiki/Graph-Managers-with-Frontera).

**Other workflow components handle the frontier.** In this approach, which is the recommended one, the spiders have
no awareness of the frontier at all. A **crawl manager** reads from the frontier the work for each job and passes it
to the spider job as an argument. A **consumer** — the issuer that reads the items of the finished spider jobs —
extracts from them the new work discovered by the spiders and writes it into the frontier:

```
            ┌──────────────── frontier ◄──────────────┐
            │                                         │ new seeds
            ▼ reads seeds                             │
     crawl manager ──► spider jobs ──► items ──► consumer ──► next stages
                     (seeds as argument)
```

Each slot has a single reader (the crawl manager) and a single writer (the consumer), so the single writer rule is
satisfied by design. The spiders only crawl, so they are simple and can be developed, tested and run standalone with
some seeds by command line. And the number of spider jobs running in parallel is only a parameter of the crawl
manager: it can be increased or decreased at any time, with no change in the frontier layout.


## Seeds instead of urls

A first concern with the second approach is volume. A spider that reads its requests from the frontier can consume
thousands of urls per job, while a spider argument cannot carry thousands of urls. The solution is to change what
is stored in the frontier. Instead of the target (leaf) urls, the frontier stores **seeds**: the starting points from
where the spider discovers, and eventually visits, the leaf urls. Typical seeds are category listings, search
keywords, tags, or user publication pages (for example, all the articles published by an author). A seed is
usually much shorter than a url, too: a tag, a username, an id, from which the spider builds the starting url
itself.

For example, in a site whose articles can be listed by tag and by author, the frontier would hold two kinds of
seeds, each in its own slot, and the spider would receive a batch of them as a JSON list argument:

```
slot mysite.com_tags      python, scraping, databases, ...
slot mysite.com_authors   john-doe, jane-roe, ...

$ scrapy crawl mysite.com -a seeds='["python", "scraping"]' -a seeds_type=tags
```

The articles found in a tag listing have authors, and other tags: the consumer extracts them from the items and
writes them back into the corresponding slots, and thanks to the fingerprint deduplication of the frontier, each
seed is crawled only once. The crawl feeds itself until no new seeds are discovered. The following chapters
develop this design in detail.

When the work can't be reduced to seeds, and the frontier must hold the urls themselves, the crawl manager can still
keep the spiders away from the frontier: it reads the urls and passes them to each job in a batch file. See
[Url frontiers: batch files built from the frontier](https://github.com/scrapinghub/shub-workflow/wiki/Feeding-Spiders#url-frontiers-batch-files-built-from-the-frontier).


## Other frontiers

Workflows defined with shub-workflow are not limited to the HCF. A **folder of batch files** in S3 or GCS is a
frontier too: a producer writes files into it, and a crawl manager claims them one by one and passes each file path
to a spider job, which reads its work from it. The issuers of the previous chapters already produce and consume
exactly this kind of folders, and the filesystem helper
([`shub_workflow/utils/futils.py`](https://github.com/scrapinghub/shub-workflow/blob/master/shub_workflow/utils/futils.py))
handles S3, GCS and local files with the same interface. Folders of files are the natural choice when each unit of
work is big (thousands of urls, a list of files to download), or when the frontier is produced by a processing
pipeline rather than by the crawl itself. Both kinds can be mixed in the same workflow.


---

Next Chapter: [Independent Agents and Role Separation](https://github.com/scrapinghub/shub-workflow/wiki/Independent-Agents-and-Role-Separation)
