# What is shub-workflow

`shub-workflow` is a suite of classes for defining and controlling complex workflow of spiders and scripts running over scrapinghub ScrapyCloud platform. It also provides additional tools for performing specific, frequently needed tasks, like data delivering, job cloning, and a base class for defining scripts meant to  perform custom tasks in the context of a workflow.

There are a couple of related libraries that frequently work together with `shub-workflow`, because scrapy spiders workflows usually imply relying on ScrapyCloud frontier (HCF) capabilities:

- [hcf-backend](https://github.com/scrapinghub/hcf-backend). A HCF backend for [Frontera](https://github.com/scrapinghub/frontera)
- A fully functional [Scrapy](https://github.com/scrapy/scrapy) scheduler compatible with [Frontera](https://github.com/scrapinghub/frontera).

Even more, `hcf-backend` provides a crawl manager subclassed from `shub-workflow` base crawl manager class, which facilitates the scheduling of consumer spiders (spiders that consumes requests from a frontier) and can be one task of a workflow. In the present tutorial we will exemplify the usage of them too.

**Note: This tutorial assumes appropiate knowledge of ScrapyCloud platform, how to use it, deploy code and scripts on it, etc.**

# Installation

`pip install shub-workflow`

# Simplest workflow with one spider task.

The simplest workflow can be defined with the [CrawlManager](https://github.com/scrapinghub/shub-workflow/blob/master/shub_workflow/crawl.py) class. This class schedules a single spider job. Not much useful by itself, but it helps to illustrate basic concepts. The first step is to create a crawl manager script in your project repository for deploying in ScrapyCloud. Save the following lines in a file called, for example, `crawl_manager.py`:

```
from shub_workflow.crawl import CrawlManager

if __name__ == '__main__':
    crawl_manager = CrawlManager()
    crawl_manager.run()
```

Let's analyze the help printed when the script is called without parameters from command line:

```
# python crawl_manager.py --help
usage: You didn't set description for this script. Please set description property accordingly.
       [-h] [--project-id PROJECT_ID] [--name NAME] [--flow-id FLOW_ID]
       [--loop-mode SECONDS] [--max-running-jobs MAX_RUNNING_JOBS] [--tag TAG]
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
  --loop-mode SECONDS   If provided, manager will run in loop mode, with a
                        cycle each given number of seconds. Default: 0
  --max-running-jobs MAX_RUNNING_JOBS
                        If given, don't allow more than the given jobs running
                        at once. Default: inf
  --tag TAG             Add given tag to the scheduled jobs. Can be given
                        multiple times.
  --spider-args SPIDER_ARGS
                        Spider arguments dict in json format
  --job-settings JOB_SETTINGS
                        Job settings dict in json format
  --units UNITS         Set number of ScrapyCloud units for each job
```

Some of the options are inherited from parent classes, other ones are added by `CrawlManager` class. A first message that may grab your attention, is the initial description message: `You didn't set description for this script. Please set description property accordingly.`. Every script subclassed from base shub_workflow script class will print this message if a description for it (or a parent class) was not created. For creating it you have to add the property `description`. In our example, it could be something like this:

```
from shub_workflow.crawl import CrawlManager as SHCrawlManager

class CrawlManager(SHCrawlManager):
    @property
    def description(self):
        return 'Crawl manager for MyProject.'

if __name__ == '__main__':
    crawl_manager = CrawlManager()
    crawl_manager.run()
```

Let's focus on the command line options and arguments. The first three options come also from the base shub_workflow script class. When the script runs in ScrapyCloud, the project id where it operates is autodetected: by default it is the id of the ScrapyCloud project where the script itself is running. In the context of a script that schedules other jobs, like our crawl manager, this project id determines the target project where these jobs must run. And for some applications you may want to be a different project than the one where the script is running. Also, it is possible to run the script outside scrapy cloud for faster tests, and this case, project id cannot be autodetected: you must provide it either with the `--project-id` option, or the `PROJECT_ID` environment variable.