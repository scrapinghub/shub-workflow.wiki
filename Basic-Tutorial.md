## What is shub-workflow

`shub-workflow` is a suite of classes for defining and controlling complex workflow of spiders and scripts running over zyte ScrapyCloud platform. It also provides
additional tools for performing specific, frequently needed tasks, like data delivering, job cloning, and a base class for defining scripts meant to  perform custom
tasks in the context of a workflow.

There are a couple of related libraries that frequently work together with `shub-workflow`, because scrapy spiders workflows usually imply relying on ScrapyCloud
frontier (HCF) capabilities:

- [hcf-backend](https://github.com/scrapinghub/hcf-backend). A HCF backend for [Frontera](https://github.com/scrapinghub/frontera)
- A fully functional [Scrapy](https://github.com/scrapy/scrapy) scheduler compatible with [Frontera](https://github.com/scrapinghub/frontera).

Even more, `hcf-backend` provides a crawl manager subclassed from `shub-workflow` base crawl manager class, which facilitates the scheduling of consumer spiders (spiders
that consumes requests from a frontier) and can be one task of a workflow. In the present tutorial we will exemplify the usage of them too.

So, this tutorial is not only about `shub-workflow`. It is also about `hcf-backend` and `scrapy-frontera`. However, you can define workflows with `shub-workflow` without using
at all `hcf-backend`, not even `scrapy-frontera`. But provided your use case is not extremely simple, you may need to build your own crawl manager component and/or a
frontera backend compliant with scrapy-frontera for your particular usage. We use `hcf-backend` in this tutorial only because we need to exemplify the usage of
`shub-workflow` in some way, and because it provides a widely used approach.

**Note 1: This tutorial assumes appropiate knowledge of ScrapyCloud platform, how to use it, deploy code and scripts on it, etc.**
**Note 2: All components included here are still under important development process. This tutorial is based on newests versions of them, so if you don't have last ones,
don't expect they will work exactly as described here. Also expect some bugs. Updating to last versions is strongly recommended.**

## Installation

`pip install shub-workflow`

For running examples in this tutorial, you will also need:

```
pip install hcf-backend
pip install scrapy-frontera
```

## Simplest workflow with one spider task.

The simplest workflow can be defined with the [CrawlManager](https://github.com/scrapinghub/shub-workflow/blob/master/shub_workflow/crawl.py) class. This class schedules a
single spider job. Not much useful by itself, but it helps to illustrate basic concepts. The first step is to create a crawl manager script in your project repository for
deploying in ScrapyCloud. Save the following lines in a file called, for example, `script/crawlmanager.py`:

```python
from shub_workflow.crawl import CrawlManager

if __name__ == '__main__':
    crawlmanager = CrawlManager()
    crawlmanager.run()
```

and add a proper scripts line on your project `setup.py`. For example:

```python
import glob
from setuptools import setup, find_packages                                                                                                                                     

setup(
    name             = 'project',
    version          = '1.0',
    packages         = find_packages(),
    scripts          = glob.glob('scripts/*.py'),
    entry_points     = {'scrapy': ['settings = myproject.settings']}
)
```

Let's analyze the help printed when the script is called without parameters from command line:

```
# python crawlmanager.py -h
usage: You didn't set description for this script. Please set description property accordingly.
       [-h] [--project-id PROJECT_ID] [--name NAME] [--flow-id FLOW_ID] [--tag TAG]
       [--loop-mode SECONDS] [--max-running-jobs MAX_RUNNING_JOBS]
       [--spider-args SPIDER_ARGS] [--job-settings JOB_SETTINGS]
       [--units UNITS]
       spider

positional arguments:
  spider                Spider name

optional arguments:
  -h, --help            show this help message and exit
  --project-id PROJECT_ID
                        Overrides target project id.
  --name NAME           Script name.
  --flow-id FLOW_ID     If given, use the given flow id.
  --tag TAG             Add given tag to the scheduled jobs. Can be given
                        multiple times.
  --loop-mode SECONDS   If provided, manager will run in loop mode, with a
                        cycle each given number of seconds. Default: 0
  --max-running-jobs MAX_RUNNING_JOBS
                        If given, don't allow more than the given jobs running
                        at once. Default: inf
  --spider-args SPIDER_ARGS
                        Spider arguments dict in json format
  --job-settings JOB_SETTINGS
                        Job settings dict in json format
  --units UNITS         Set number of ScrapyCloud units for each job
```

Some of the options are inherited from parent classes, other ones are added by `CrawlManager` class. A first message that may grab your attention, is the initial
description message: `You didn't set description for this script. Please set description property accordingly.`. Every script subclassed from
[base script class](https://github.com/scrapinghub/shub-workflow/blob/master/shub_workflow/script.py) will print this message if a description for it (or a parent
class) was not created. For creating it you have to add the property `description`. In our example, it could be something like this:

```python
from shub_workflow.crawl import CrawlManager as SHCrawlManager

class CrawlManager(SHCrawlManager):

    @property
    def description(self):
        return 'Crawl manager for MyProject.'

if __name__ == '__main__':
    crawlmanager = CrawlManager()
    crawlmanager.run()
```

Let's focus on the command line options and arguments. The first four options also come from the base script class.

When a script runs in ScrapyCloud, the project id where it operates is autodetected: by default it is the id of the ScrapyCloud project where the script itself is running.
In the context of a script that schedules other jobs (from now on, a *manager script*), like our crawl manager, this project id determines the target project where these
children jobs must run. But for some applications you may want to run jobs in a different project than the one where the manager is running. So you can provide `--project-id`
option for those cases. Also, it is possible to run the manager outside scrapy cloud. In this case, project id cannot be autodetected, so you must provide it either with the
`--project-id` option, or the `PROJECT_ID` environment variable.

The flow id identifies a specific instance of a workflow. It is autogenerated and added to the job tags of the manager script and propagated to all its scheduled children.
In this way different jobs running in ScrapyCloud can be related to the same instance of a workflow, and allows consistency between different jobs running on it in ways
that we will see later. You may want to override the flow id via command line when resuming jobs, for example, or for manually scheduling jobs associated to a specific
workflow instance. For the simple case of this section of the tutorial, it plays a merely informative role.

The `--name` option allows to assign a workflow name to the script. The same script can run in the context of many different workflows (not only instances of the same
workflow), and a name identification can be useful in some situations. We will see examples of usage later.

The `--tag` command line option allows to add custom tags to the children jobs.

The following two options come from the [base workflow manager](https://github.com/scrapinghub/shub-workflow/blob/master/shub_workflow/base.py) class. By default, a
workflow manager script performs a single loop and exits. The crawl manager for example, will schedule a spider job and finish. Most workflows however, need its manager
to work in loop mode, for scheduling new jobs as previous ones finishes, monitoring the status of the workflow, etc. In order the crawl manager script to work in loop mode,
you can either:

- In your custom crawl manager class, set the class attribute `loop_mode` to an integer that determines the number of seconds that manager must sleep between each loop
execution (except if you set `loop_mode = 0`, which is the default and disables looping).

- You can override the default looping value in your class with the command line option `--loop-mode`.

Another configuration inherited from the base workflow manager allows to set the maximal number of children jobs that can be running at a given moment. By default
there is no maximal. You can put a limit to this number either by class attribute `default_max_jobs`, or by command line option `--max-running-jobs`.

The remaining set of options, and the main argument, are added by the `CrawlManager` class itself and they are self explicative, considering the purpose of the crawl manager script.

So, let's exemplify the usage of the crawl manager. Let's suppose you have a spider called `amazon.com` that accepts some parameters like `department` and `search_string`.
From command line, assuming you have a fully installed development environment for your project, you may call your script in this way:

```
PROJECT_ID=<project id> crawlmanager.py amazon.com --spider-args='{"department": "books", "search_string": "winnie the witch"}' --job-settings='{"CONCURRENT_REQUESTS": 2}'
```

The loop mode is disabled by default, so when we execute the line above, the spider 'amazon.com' will be scheduled once, and then the crawl manager exits. However, if you
enable loop mode, on each loop cycle it will check whether the spider finished and if so, stop itself with the same close reason as the spider job. Thus its loop logic
is very simple (check the `workflow_loop()` method of [CrawlManager class](https://github.com/scrapinghub/shub-workflow/blob/master/shub_workflow/crawl.py)), and not much
useful really. You could just have scheduled the spider directly, without need of an intermediary crawl manager. This class is rather meant for providing a base class
for more complex crawl managers, like the one coming in hcf-backend package.
