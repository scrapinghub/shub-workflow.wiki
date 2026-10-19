Previous Chapter: [Issuers](https://github.com/scrapinghub/shub-workflow/wiki/Issuers)

---

* [A crawl followed by a delivery](https://github.com/scrapinghub/shub-workflow/wiki/Graph-Managers#a-crawl-followed-by-a-delivery)
* [Making deliveries](https://github.com/scrapinghub/shub-workflow/wiki/Graph-Managers#making-deliveries)
* [When to use a graph manager](https://github.com/scrapinghub/shub-workflow/wiki/Graph-Managers#when-to-use-a-graph-manager)


## A crawl followed by a delivery

Lets suppose we have the following spider:


```python
class MySiteArticlesSpider(Spider):

    name = 'mysite.com'
    url = None

    def start_requests(self):
        assert self.url is not None, "Missing required argument 'url'."
        yield Request(self.url, dont_filter=True)

    def parse(self, response):
        (... link discovery logic ...)
        yield Request(..., callback=self.parse_article)

    def parse_article(self, response):
        (... actual implementation of the article parsing method ...)
```

and we need to schedule it multiple times with different start urls. We can use a `GeneratorCrawlManager` instance for this, as we did in the previous chapter. The urls may come
from an external source like s3, HS collections, HCF (Hubstorage Crawl frontier, see next chapters), etc, or may be hardcoded in the crawl manager.

In many use cases the crawl manager and the spider would be enough for fulfilling the project requirements. But lets suppose we want to deliver a final single file with all the items
from all the scheduled spider jobs.

> **Full reference:** this chapter is an example-led introduction. For the complete reference of the
> graph manager and task classes, see
> [Appendix E: Graph Manager Classes](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-E:-Graph-Manager-Classes).

Here comes the `GraphManager` to the rescue. Graph managers allow to define arbitrary workflows of spiders and scripts running in ScrapyCloud, and create dependencies between them.
For our case, we need to define a workflow where the crawl manager runs first, and a deliver script runs next, once the crawl manager finishes execution:


```python
import time
from typing import Tuple

from shub_workflow.graph import GraphManager
from shub_workflow.graph.task import Task

class MyArticlesGraphManager(GraphManager):

    name = "articles_flow"
    loop_mode = 120

    def configure_workflow(self) -> Tuple[Task]:

        crawlTask = Task("crawl", "py:crawlmanager.py", init_args=["mysite.com"])

        myfilename = str(int(time.time()))
        deliverTask = Task("deliver", "py:deliver.py", init_args=["spider:mysite.com", f"--output-file=s3://mybucket/myfolder/{myfilename}.jl"])
        crawlTask.add_next_task(deliverTask)

        return (crawlTask,)
```

Lets save this code into `scripts/flowmanager.py`. The workflow is defined via the `configure_workflow()` method. This method defines two tasks: `crawl`
and `deliver`. The `crawl` task instructs the graph manager to schedule the crawl manager with the appropiate arguments. The `deliver` task
do the same for the deliver script (see next section on how to implement the deliver script). The line `crawlTask.add_next_task(deliverTask)` instruct the graph manager
to schedule the `deliver` task immediately after the `crawl` task is completed. The return value of the `configure_workflow()` method is a tuple of tasks indicating the root tasks. In our case,
just the `crawl` task.

In order to execute this workflow, the script must be invoked in this way:

```
$ python flowmanager.py --root-jobs
```

The flag `--root-jobs` instruct the graph manager to start execution with the root jobs defined in the return value of `configure_workflow()`. Eventually this can be altered
(see the graph manager command line help).

## Making deliveries

We didn't define the `deliver.py` script. It may be any script that reads all jobs from this specific workflow instance, merges them, and delivers. As we saw in the
[Issuers](https://github.com/scrapinghub/shub-workflow/wiki/Issuers#delivery-is-a-configuration) chapter, a delivery is an issuer: an `IssuerScriptWithSCJobInput`
reads the finished jobs of a target spider, processes their items, and writes batch output. We take advantage of the fact that all jobs within the same workflow instance share the same
`FLOW_ID` tag — a value different from other workflow instances, even ones initiated by the same graph manager script — so, by filtering the read jobs on that tag, the deliver reads all
and only the spider jobs belonging to this crawl. This lets us run multiple crawls and deliver scripts at the same time.

Let's suppose we want to deliver our job items into a single s3 file (the fs helper also supports GCS and local file storage), so we would add to our project the script `scripts/deliver.py`:


```python
import logging

from shub_workflow.issuer import IssuerScriptWithSCJobInput, IssuerItem, ItemId


class MyItem(IssuerItem):
    url: str


class MyDeliverScript(IssuerScriptWithSCJobInput[MyItem]):

    dedupe = False                  # we just gather this crawl's items; no dedup needed
    close_on_no_inputs = True       # read the finished jobs once, then stop
    scope_input_to_flow_id = True   # read only THIS workflow instance's jobs (its FLOW_ID tag)
    default_filesize = 10_000_000   # keep every item of the workflow in a single output file

    def add_argparser_options(self):
        super().add_argparser_options()
        self.argparser.add_argument("--output-file")

    def build_item_id(self, item: MyItem) -> ItemId:
        return ItemId(item["url"])            # any field that identifies an item

    def compute_destination_filename(self, output_slot, source) -> str:
        return self.args.output_file          # everything goes to the single --output-file


if __name__ == '__main__':
    from shub_workflow.utils import get_kumo_loglevel
    logging.basicConfig(format="%(asctime)s %(name)s [%(levelname)s]: %(message)s", level=get_kumo_loglevel())

    MyDeliverScript().run()

```

The deliver targets the crawl's spider through the issuer's `target` argument (`spider:mysite.com`); `scope_input_to_flow_id = True` restricts the read jobs to those tagged with this run's
`FLOW_ID`, so it delivers all and only this workflow instance's jobs (the graph manager tags every child job with its `FLOW_ID`). It writes every item to the single `--output-file` (a
project-specific option): each item is issued (with `dedupe=False`, nothing is dropped) and, thanks to the large `default_filesize` and `close_on_no_inputs=True`, they are all flushed to one file
when the run completes. See [Appendix G: Issuer Classes](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-G:-Issuer-Classes) for the full issuer reference — the delivery
configuration, `scope_input_to_flow_id`, the `post_process_input_items` hook, and migrating an old `BaseDeliverScript` (now deprecated).

> **💡 Claude assistance.** shub-workflow ships a [Claude Code](https://claude.com/claude-code)
> plugin, [`shub-workflow-toolkit`](https://github.com/scrapinghub/shub-workflow/tree/master/plugins/shub-workflow-toolkit),
> whose `shub-workflow-issuers` skill teaches Claude how to build issuer-based deliver scripts and
> migrate deprecated `BaseDeliverScript` ones. Install it as described in the
> [repository README](https://github.com/scrapinghub/shub-workflow#claude-code-plugin) and Claude
> will be able to assist you.

## When to use a graph manager

A graph manager is the right tool when a workflow is a **short sequence of steps in a strict order**, each step
starting only once the previous one has completed, and when the whole sequence runs as one unit: started, monitored,
resumed and reported as a whole. Typical cases:

- a crawl followed by the delivery of its results, as in the example above;
- a periodic process consisting of a few scripts that must run one after the other. For example, a weekly report
  where a first script classifies the events of the week and a second one sends the results:

  ```python
  class ReportGraphManager(GraphManager):

      name = "weekly_report"
      loop_mode = 120

      def configure_workflow(self) -> Tuple[Task]:
          classify = Task("classify", "py:classify_events.py")
          send = Task("send", "py:send_report.py")
          classify.add_next_task(send)
          return (classify,)
  ```

  scheduled weekly with `--root-jobs` by a ScrapyCloud periodic job;
- a per request process: each time a new request arrives, a new workflow instance prepares the inputs and runs the
  crawl for that request alone.

In all of them the graph manager is short lived, and coordinates few tasks.

When a project grows, however — many spiders running continuously, frontiers to feed, several processing stages,
each one with its own pace —, coordinating everything from a single central graph becomes harder and harder: the
manager must know the status of every component, every change in one of them affects the graph, and resuming a
large stopped graph is complex. Later chapters describe a different architecture for these cases, where every
component is scheduled independently and coordinates with the others only through the storage. Both approaches
are not exclusive: a project built in that way can still use small graph managers for the sequences above.

> **💡 Claude assistance.** shub-workflow ships a [Claude Code](https://claude.com/claude-code)
> plugin, [`shub-workflow-toolkit`](https://github.com/scrapinghub/shub-workflow/tree/master/plugins/shub-workflow-toolkit),
> whose `shub-workflow-graph-managers` skill teaches Claude how to build, update and debug graph managers. Install
> it as described in the [repository README](https://github.com/scrapinghub/shub-workflow#claude-code-plugin) and
> Claude will be able to assist you.

---

Next Chapter: [Managing Hubstorage Crawl Frontiers](https://github.com/scrapinghub/shub-workflow/wiki/Managing-Hubstorage-Crawl-Frontiers)
