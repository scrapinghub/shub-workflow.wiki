Previous Chapter: [Workflow Fundamentals](https://github.com/scrapinghub/shub-workflow/wiki/Workflow-Fundamentals)

---

* [Simplest workflow with one spider task](https://github.com/scrapinghub/shub-workflow/wiki/Crawl-Managers#simplest-workflow-with-one-spider-task)
* [Periodic Crawl Manager](https://github.com/scrapinghub/shub-workflow/wiki/Crawl-Managers#periodic-crawl-manager)
* [Generator Crawl Manager](https://github.com/scrapinghub/shub-workflow/wiki/Crawl-Managers#generator-crawl-manager)
* [Handling bad outcomes](https://github.com/scrapinghub/shub-workflow/wiki/Crawl-Managers#handling-bad-outcomes)
* [Finished ok hook](https://github.com/scrapinghub/shub-workflow/wiki/Crawl-Managers#finished-ok-hook)
* [Deferring jobs](https://github.com/scrapinghub/shub-workflow/wiki/Crawl-Managers#deferring-jobs)
* [Scheduling jobs concurrently](https://github.com/scrapinghub/shub-workflow/wiki/Crawl-Managers#scheduling-jobs-concurrently)
* [Crawl managers scheduled automatically](https://github.com/scrapinghub/shub-workflow/wiki/Crawl-Managers#crawl-managers-scheduled-automatically)


## Simplest workflow with one spider task

The simplest workflow can be defined with the [CrawlManager](https://github.com/scrapinghub/shub-workflow/blob/master/shub_workflow/crawl.py) class. This class schedules a
single spider job. Not much useful by itself, but it helps to illustrate basic concepts.

> **Full reference:** this chapter is an example-led introduction. For the complete reference of all
> crawl manager classes — their attributes, methods and hooks — see
> [Appendix D: Crawl Manager Classes](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-D:-Crawl-Manager-Classes).

The first step is to create a crawl manager script in your project repository for deploying in ScrapyCloud. Save the following lines in a file called, for example,
`scripts/crawlmanager.py`:

```python
import logging

from shub_workflow.crawl import CrawlManager

if __name__ == '__main__':
    from shub_workflow.utils import get_kumo_loglevel
    logging.basicConfig(format="%(asctime)s %(name)s [%(levelname)s]: %(message)s", level=get_kumo_loglevel())

    crawlmanager = CrawlManager()
    crawlmanager.run()
```

and add a proper scripts line on your project `setup.py`. For example:

```python
from setuptools import setup, find_packages                                                                                                                                     

setup(
    name             = 'project',
    version          = '1.0',
    packages         = find_packages(),
    scripts          = ['scripts/crawlmanager.py'],
    entry_points     = {'scrapy': ['settings = myproject.settings']}
)
```

Let's analyze the help printed when the script is called without parameters from command line:

```
> python crawlmanager.py -h
usage:
    Schedules a single spider job. If loop mode is enabled, it will shutdown only after the scheduled spider
    finished. Close reason of the manager will be inherited from spider one.

       [-h] [--program PROGRAM] [--program-variables PROGRAM_VARIABLES]
       [--project-id PROJECT_ID] [--flow-id FLOW_ID]
       [--children-tag CHILDREN_TAG] [--load-sc-settings]
       [--loop-mode SECONDS] [--max-running-time SECONDS]
       [--max-running-jobs MAX_RUNNING_JOBS] [--spider-args SPIDER_ARGS]
       [--job-settings JOB_SETTINGS] [--units UNITS]
       name spider

positional arguments:
  name                  Script name.
  spider                Spider name

options:
  -h, --help            show this help message and exit
  --program PROGRAM, -g PROGRAM
                        Use command line program shortcut with the given
                        alias.
  --program-variables PROGRAM_VARIABLES, -v PROGRAM_VARIABLES
                        Set keyword arguments for program shortcut. Format:
                        key1:val1,key2:val2,...
  --project-id PROJECT_ID
                        Either numeric id, or entry keyword in
                        scrapinghub.yml. Overrides target project id.
  --flow-id FLOW_ID     If given, use the given flow id.
  --children-tag CHILDREN_TAG, -t CHILDREN_TAG
                        Additional tag added to the scheduled jobs. Can be
                        given multiple times.
  --load-sc-settings    If provided, and running on a local environment, load
                        scrapy cloud settings.
  --loop-mode SECONDS   If provided, manager will run in loop mode, with a
                        cycle each given number of seconds. Default: 0
  --max-running-time SECONDS
                        Set max time, in seconds, after which the script will
                        auto shutdown. A random positive jitter of up to
                        max_running_time_jitter (class attribute, default 5%)
                        of this value is added.
  --max-running-jobs MAX_RUNNING_JOBS
                        If given, don't allow more than the given jobs running
                        at once. Default: 1000
  --spider-args SPIDER_ARGS
                        Spider arguments dict in json format
  --job-settings JOB_SETTINGS
                        Job settings dict in json format
  --units UNITS         Set default number of ScrapyCloud units for each job
```

Some of the options are inherited from parent classes, other ones are added by `CrawlManager` class. The first lines of the help show the
description of the script. A crawl manager uses its class docstring as description, so here we see the docstring of the base `CrawlManager` class.
Other scripts subclassed from the [base script class](https://github.com/scrapinghub/shub-workflow/blob/master/shub_workflow/script.py) print instead
`You didn't set description for this script. Please set description property accordingly.` if neither them nor a parent class define a description.
In both cases, you can set your own description with a docstring in your crawl manager class, or with the property `description`. In our example, it
could be something like this:

```python
import logging

from shub_workflow.crawl import CrawlManager as SHCrawlManager


class CrawlManager(SHCrawlManager):

    name = "crawl"

    @property
    def description(self):
        return 'Crawl manager for MyProject.'


if __name__ == '__main__':
    from shub_workflow.utils import get_kumo_loglevel
    logging.basicConfig(format="%(asctime)s %(name)s [%(levelname)s]: %(message)s", level=get_kumo_loglevel())

    crawlmanager = CrawlManager()
    crawlmanager.run()
```

Let's focus on the command line options and arguments. We will describe here the ones that are most relevant for a crawl manager. The
others are explained in other chapters:

- `--program` / `-g` and `--program-variables` / `-v`: command line shortcuts, that any script can define. See
  [Programs: reusable command line shortcuts](https://github.com/scrapinghub/shub-workflow/wiki/ScanJobs#programs-reusable-command-line-shortcuts).
- `--load-sc-settings`: when running the script locally, load the ScrapyCloud project settings, as the script would see them when running in
  ScrapyCloud. See [Appendix B: Script Classes](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-B:-Script-Classes#arguments-it-adds).
- `--max-running-time`: close the script after the given number of seconds, plus a small random jitter. See
  [One-shot and loop scripts](https://github.com/scrapinghub/shub-workflow/wiki/Workflow-Fundamentals#one-shot-and-loop-scripts).

The first options described are inherited from the base script class.

* `--project-id`

When a shub-workflow script runs in ScrapyCloud, the project id where it operates is autodetected: by default it is the id of the ScrapyCloud project where the script itself is running.
In the context of a script that schedules other jobs (from now on, a *manager script*), like our crawl manager, this project id determines the target project where these
children jobs must run. But for some applications you may want to run jobs in a different project than the one where the manager is running. So you can provide `--project-id`
option for those cases. Also, it is possible to run the manager outside scrapy cloud. In this case, project id cannot be autodetected, so you must provide it either with the
`--project-id` option, or the `PROJECT_ID` environment variable.

When a shub-workflow script is invoked on command line, it tries to guess the project id from `default` entry in project `scrapinghub.yml`. For overriding or providing when such entry is not available,
use either the `PROJECT_ID` environment variable, or the `--project-id` command line option)

* `name` (positional)

A name is **required** by any object derived from `WorkFlowManager` (and therefore by any crawl manager). Set it via the `name` class attribute, or pass it as the first positional argument on the command line. This name assigns a workflow name to the script. The same script can run in the context of many different workflows
(not only instances of the same workflow), and a name identification is useful in many situations, like recognizing owned jobs on workflow resuming. In addition, different scripts that may run on the same workflow, must have different names.
See [Workflow identity: name and flow id](https://github.com/scrapinghub/shub-workflow/wiki/Workflow-Fundamentals#workflow-identity-name-and-flow-id).

* `--flow-id`

The flow id identifies a specific instance of a workflow. If this option is not provided, it is autogenerated and added to the job tags of the manager script itself, and propagated to
all its scheduled children. In this way different jobs running in ScrapyCloud can be related to the same instance of a workflow, and allows consistency between different jobs running on
it in ways that we will see later. You may want also to override the flow id via command line when resuming jobs, for example, or for manually scheduling jobs associated to a specific
workflow instance.

* `--children-tag`

The `--children-tag` (or `-t`) command line option allows to add custom tags to the children jobs.

* `--loop-mode`

By default, a workflow manager script performs a single loop and exits. The crawl manager for example, will schedule a spider job and finish. But if you set loop mode, it will continue
alive, looping each every given seconds, and checking on each loop the status of the scheduled job. Once the job is finished, the crawl manager finishes too. Not much useful
for this crawl manager. Most workflows however, need its manager to work in loop mode, for scheduling new jobs as previous ones finishes, monitoring the status of the
workflow, etc. In order the crawl manager script to work in loop mode, you can either:

- In your custom crawl manager class, set the class attribute `loop_mode` to an integer that determines the number of seconds that manager must sleep between each loop
execution (except if you set `loop_mode = 0`, which is the default and disables looping).

- You can override the default looping value in your class with the command line option `--loop-mode`.

* `--max-running-jobs`

Another configuration inherited from the base workflow manager allows to set the maximal number of children jobs that can be running at a given moment. By default
this limit is 1000. You can change it either by the class attribute `default_max_jobs`, or by the command line option `--max-running-jobs`.

The remaining set of options (`--spider-args`, `--job-settings`, `--units`), and the main argument (`spider`), are added by the `CrawlManager` class itself and they are self explicative, considering the purpose of the crawl manager script.

So, let's exemplify the usage of the crawl manager. Let's suppose you have a spider called `mysite.com` that accepts some parameters like `section` and `search_string`.
From command line, assuming you have a fully installed development environment for your project, you may call your script in this way:

```
> python crawlmanager.py crawl mysite.com --spider-args='{"section": "books", "search_string": "winnie the witch"}' --job-settings='{"CONCURRENT_REQUESTS": 2}'
```

(the first positional argument, `crawl`, is the name. It is not required if the class has the `name` attribute)

All crawl managers support implicit target spider via the class attribute `spider`. If provided, the `spider` command line argument is unavailable:

```python

class MyCrawlManager(...):

    name = 'crawl'
    loop_mode = 120
    spider = "mysite.com"

```

So the command line call will be the same as before, but without the `spider` argument:

```
> python crawlmanager.py [--spider-args=... ...]
```


## Periodic Crawl Manager

The periodic crawl manager is very similar to the simplest one described in previous section. But instead of scheduling a simple spider job,
on each loop it will check periodically for the job status. And when the job finishes, it schedules a new job. For activating this behaviour
you need to set loop mode as explained above. Example:


```python
import logging

from shub_workflow.crawl import PeriodicCrawlManager


class CrawlManager(PeriodicCrawlManager):

    name = 'crawl'
    # check every 180 seconds the status of the scheduled job
    loop_mode = 180
    spider = "mysite.com"

    @property
    def description(self):
        return 'Periodic Crawl manager for MyProject.'


if __name__ == '__main__':
    from shub_workflow.utils import get_kumo_loglevel
    logging.basicConfig(format="%(asctime)s %(name)s [%(levelname)s]: %(message)s", level=get_kumo_loglevel())

    crawlmanager = CrawlManager()
    crawlmanager.run()
```


## Generator Crawl Manager

This crawl manager also schedules a spider periodically (in fact, it is a sub class of the `PeriodicCrawlManager`), but instead of being controlled
by an infinite loop, it is controlled by a generator that provides the arguments for each spider job it will schedule. Once the generator stops
iterating and all scheduled jobs are completed, the crawl manager finishes itself.

The generator method is an abstract class method that need to be overridden. It must yield dictionaries with {argument name: argument value} pairs.
Each new yielded dictionary will override the base spider arguments already defined by command line, if any.

On each loop, it will check whether the number of running spiders is below the max number of jobs allowed (controlled either by attribute `default_max_jobs`
or by command line). If so, it will take multiple dictionaries of arguments from the generator (as much as to fill the free slots), and schedule a new job for each one.
For other details see the code.

This is useful, for example, when each spider job need to process files from an s3 folder. A very simple example:


```python
from shub_workflow.crawl import GeneratorCrawlManager
from shub_workflow.utils.futils import list_folder


INPUT_FOLDER = "s3://mybucket/myinputfolder"


class CrawlManager(GeneratorCrawlManager):

    name = 'crawl'
    loop_mode = 120
    default_max_jobs = 4
    spider = "myspider"

    description = "My generator manager"

    def set_parameters_gen(self):
        for input_file in list_folder(INPUT_FOLDER):
            yield {
                "input_file": input_file,
            }
```

Here, the attribute `spider` (or the command line argument for the spider, in case the attribute is not provided) indicates which spider use by default when scheduling
a new job. In the above example, the spider `myspider` with argument `input_file=<...>` will be scheduled for each input file found at the listed folder.

However, the spider name itself can be included in the yielded parameters. Example:


```python
from shub_workflow.crawl import GeneratorCrawlManager
from shub_workflow.utils.futils import list_folder


INPUT_FOLDER = "s3://mybucket/myinputfolder"


class CrawlManager(GeneratorCrawlManager):

    name = 'crawl'
    loop_mode = 120
    default_max_jobs = 4
    spider = "myspider"

    description = "My generator manager"

    def set_parameters_gen(self):
        for input_file in list_folder(INPUT_FOLDER):
            spider = input_file.split("_")[0]
            yield {
                "spider": spider,
                "input_file": input_file,
            }
```

In the specific example code above the class attribute `spider` may seem unnecessary. However, if not specified (that is, set to `None`), the command line
will require an spider name as argument, as explained in the first section of this chapter. In order to prevent this, you can either set it, as in the example, to a default
value (which will be used in case one of the yielded parameters don't include it explicitly) or set to empty string (in which case you always need to include it explicitly
in the yielded paramaters).

Scrapy Cloud parameters like `project_id` (for cross project scheduling), `units`, `tags` and `job_settings` can be included on yielded parameters as well.

## Handling bad outcomes

When a spider job finishes with an abnormal finish status (outcome), we typically want to do something. For example, raising an alert somewhere, or retrying
the spider with modified spider arguments. For handling bad outcome jobs, you must override the method `bad_outcome_hook()`, available in all crawl manager classes.
This method will be called when a job finishes with any of the outcomes defined in the list attribute `self.failed_outcomes` which, by default are the following ones:

```python
    base_failed_outcomes = (
        "failed",
        "killed by oom",
        "cancelled",
        "cancel_timeout",
        "memusage_exceeded",
        "diskusage_exceeded",
        "cancelled (stalled)",
    )
```

defined in `WorkFlowManager` class. You can append any other custom failed outcome to `self.failed_outcomes`.

By default, the GeneratorCrawlManager implements a retry logic in this hook, that you can configure with the manager attribute `MAX_RETRIES` (which is defaulted to 0).
This retry operates for all failed outcomes except `cancelled` one (as it is assumed that you don't want to retry a manually cancelled job) and only if `MAX_RETRIES` is
bigger than 0.

But you can also override the bad outcome hook logic. As a simple example, lets suppose some spiders may finish with memory problems, and in that case you want to retry it with
a bigger number of units. In that case, you can add the following method to your generator crawl manager:

```python

class CrawlManager(GeneratorCrawlManager):

    (...)

    def bad_outcome_hook(self, spider, outcome, job_args_override, jobkey):
        if outcome == "memusage_exceeded" and job_args_override.get("units", 1) == 1:
            LOGGER.info(f"Job {jobkey} failed with {outcome}. Will retry with 6 units.")
            job_args_override["units"] = 6
            self.add_job(spider, job_args_override)
```

The code above instructs to add a new job with increased number of units, and all other parameters equal, when a spider finishes with outcome `memusage_exceeded`. The jobs
added with this method will run first, before continue processing the `set_parameters_gen()` generator.

Note: the method `add_job()` is only available on `GeneratorCrawlManager`. Its purpose is not compatible with the use cases of `CrawlManager` and `PeriodicCrawlManager`.

## Finished ok hook

The CrawlManager base class also provides the method `finished_ok_hook()`. This method is called when a job finishes with no bad outcome. That is, either `bad_outcome_hook()`
or `finished_ok_hook()` will be called, but not both. The default implementation does nothing. But you can implement here any action you want to be executed after each
spider job finished succesfully, including to schedule some script or another spider. The arguments of this hook are the same as in the `bad_outcome_hook()`, so you have
presumably all the data you need in order to feed and implement the desired hook action.


## Deferring jobs

Sometimes a job yielded by the generator must not be scheduled yet, even if the manager is below its maximal number
of running jobs. The max running jobs limit counts all the manager children together, so it cannot express a
limit on a subset of them. The typical case is a limit per site: you want many jobs running in parallel, but at
most one at a time against the same site, in order not to overload it. For example:

- the crawl manager schedules a broad crawl spider, which receives the target site url as an argument. All its
  jobs run the same spider, against different sites. Setting max running jobs to 1 would serialize the whole
  crawl, while what we need is to serialize only the jobs that target the same site;
- several different spiders scrape the same site (different sections, different kinds of items, etc.), even
  scheduled by different crawl managers, and you want only one of them running at a time against that site.

For these cases, override `can_schedule_job_with_params()`: when it returns `False`, the job is put aside in a
delayed queue and retried on the next loops. This is the first case:

```python
from urllib.parse import urlparse


class CrawlManager(GeneratorCrawlManager):

    (...)

    def can_schedule_job_with_params(self, params) -> bool:
        if not super().can_schedule_job_with_params(params):
            return False
        netloc = urlparse(params["spider_args"]["url"]).netloc
        running_netlocs = {
            urlparse(job_args["spider_args"]["url"]).netloc
            for _, job_args in self.get_running_jobs().values()
            if "url" in job_args.get("spider_args", {})
        }
        return netloc not in running_netlocs
```

`get_running_jobs()` returns the jobs the manager is tracking as running, `{jobkey: (spider, job_args_override)}`,
including the ones acquired from a previous instance. So, unlike checks based only on spider names, it allows to
tell apart jobs of the same spider by their arguments. Notice, however, that the jobs accepted earlier in the same
loop are not running yet, so a strict limit also needs to remember them until the next loop.

In the second case the check cannot rely on `get_running_jobs()`, which only knows the manager's own children: it
must look at all the running jobs of the project, for example with `self.get_jobs(state=["running"],
meta=["spider", "spider_args"])`. As this is a query to ScrapyCloud, compute the set of busy sites once per loop
(i.e. in `workflow_loop()` before calling `super()`), not on every call of `can_schedule_job_with_params()`.

The delayed queue lives in memory. Take this into account when yielding a job also claims an input (for example,
moves a file into a processing folder, or deletes a frontier batch): if the manager stops while the job is delayed,
the claimed input is never processed. In that case prefer to check in the generator itself, before claiming the
input. See [Appendix D: Crawl Manager Classes](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-D:-Crawl-Manager-Classes#behavior--helpers)
for the details.


## Scheduling jobs concurrently

On each loop, a generator crawl manager schedules the new jobs one by one. When it must schedule many jobs per
loop, the scheduling latency can become the bottleneck. Mixing in `AsyncSchedulerCrawlManagerMixin` makes the
manager schedule all the jobs of a loop concurrently. The generator itself remains an ordinary one:

```python
import asyncio
import logging

from shub_workflow.crawl import AsyncSchedulerCrawlManagerMixin, GeneratorCrawlManager


class CrawlManager(AsyncSchedulerCrawlManagerMixin, GeneratorCrawlManager):

    name = 'crawl'
    loop_mode = 60
    default_max_jobs = 50
    spider = "mysite.com"

    def set_parameters_gen(self):
        (...)


if __name__ == '__main__':
    from shub_workflow.utils import get_kumo_loglevel
    logging.basicConfig(format="%(asctime)s %(name)s [%(levelname)s]: %(message)s", level=get_kumo_loglevel())

    crawlmanager = CrawlManager()
    asyncio.run(crawlmanager.run())
```

Notice the different last line: the `run()` method is now a coroutine.


## Crawl managers scheduled automatically

So far we have run the crawl manager by hand. In many projects, however, crawl managers are scheduled
automatically: by a ScrapyCloud periodic job, or by another script that keeps them alive. A manager scheduled in
this way starts a new workflow instance (a new flow id) each time, so it never resumes the previous instance, and
it would not see the spider jobs that the previous one left running. Set `acquire_all_jobs = True`, so it adopts
them and counts them against its maximal number of running jobs, and `dont_acquire_finished_jobs = True` if it
doesn't need the finished ones:

```python
class CrawlManager(GeneratorCrawlManager):

    name = 'crawl'
    loop_mode = 120
    default_max_jobs = 10
    spider = "mysite.com"

    acquire_all_jobs = True
    dont_acquire_finished_jobs = True
```

Notice that the acquired jobs also fill the dedup filter of the generator crawl manager, so the parameters of a job
that is still running are not scheduled a second time. See
[Resuming and acquiring](https://github.com/scrapinghub/shub-workflow/wiki/Workflow-Fundamentals#resuming-and-acquiring)
for the difference between both mechanisms.

> **💡 Claude assistance.** shub-workflow ships a [Claude Code](https://claude.com/claude-code)
> plugin, [`shub-workflow-toolkit`](https://github.com/scrapinghub/shub-workflow/tree/master/plugins/shub-workflow-toolkit),
> whose `shub-workflow-crawl-managers` skill teaches Claude how to build, update and debug crawl managers. Install
> it as described in the [repository README](https://github.com/scrapinghub/shub-workflow#claude-code-plugin) and
> Claude will be able to assist you.


---

Next Chapter: [Issuers](https://github.com/scrapinghub/shub-workflow/wiki/Issuers)
