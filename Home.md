# Introduction

* [What is shub-workflow](https://github.com/scrapinghub/shub-workflow/wiki/Home#what-is-shub-workflow)
* [Installation](https://github.com/scrapinghub/shub-workflow/wiki/Home#installation)
* [How this tutorial is organized](https://github.com/scrapinghub/shub-workflow/wiki/Home#how-this-tutorial-is-organized)
* [Shub-workflow vs Airflow](https://github.com/scrapinghub/shub-workflow/wiki/Home#shub-workflow-vs-airflow)
* [Claude Code assistance](https://github.com/scrapinghub/shub-workflow/wiki/Home#claude-code-assistance)

## What is shub-workflow

The initial purpose of this library is to provide classes to run workflows on ScrapyCloud and fully take advantage on it, without relying on external components required by
Airflow or similar tools, from where it took inspiration.

With time it evolved to much more than that. Currently `shub-workflow` is a suite of classes for defining and controlling simple and complex workflow of spiders and scripts running over zyte ScrapyCloud
platform. It also provides additional tools for performing specific, frequently needed tasks during workflows, like data delivering, job cloning, s3 and gcs storage, aws ses mailing and bases classes
for defining scripts meant to perform custom tasks in the context of a workflow.

Many of these additional components come from the harvesting, fitting and generalization of ideas coded in many different projects, developed by many people. So the net result is a library that gathers
good practices and ideas from many people, with the aim to promote their standardization.


**Note: This tutorial assumes appropriate knowledge of ScrapyCloud platform, how to use it, deploy code and scripts on it, etc.**

## Installation

```
pip install shub-workflow
```

Some tools require optional dependencies, installed via extras:

| Extra | Enables |
| --- | --- |
| `with-s3-tools` | S3 support in the filesystem helper (`shub_workflow.utils.futils`). |
| `with-gcs-tools` | Google Cloud Storage support in the filesystem helper. |
| `with-hcf-backend` | the Hubstorage Crawl Frontier tools (`shub_workflow.utils.hcf`). |

e.g. `pip install shub-workflow[with-gcs-tools,with-hcf-backend]`.

## How this tutorial is organized

The chapters are meant to be read in order, each one building on the previous ones:

- **Foundations.** This introduction and [Workflow Fundamentals](https://github.com/scrapinghub/shub-workflow/wiki/Workflow-Fundamentals): scripts,
  jobs, and how jobs are related to each other and resumed through tags.
- **Building blocks.** The three main kinds of workflow components:
  [Crawl Managers](https://github.com/scrapinghub/shub-workflow/wiki/Crawl-Managers), which schedule spiders;
  [Issuers](https://github.com/scrapinghub/shub-workflow/wiki/Issuers), which process the data the spiders
  extract, up to its delivery; and [Graph Managers](https://github.com/scrapinghub/shub-workflow/wiki/Graph-Managers),
  which run a sequence of tasks in order.
- **Designing workflows at scale.** How to feed big crawls from a crawl frontier, and how to build complex
  workflows out of independent components with clearly separated roles:
  [Managing Hubstorage Crawl Frontiers](https://github.com/scrapinghub/shub-workflow/wiki/Managing-Hubstorage-Crawl-Frontiers)
  and [Independent Agents and Role Separation](https://github.com/scrapinghub/shub-workflow/wiki/Independent-Agents-and-Role-Separation),
  followed by the chapters that develop each part of this architecture:
  [Feeding Spiders](https://github.com/scrapinghub/shub-workflow/wiki/Feeding-Spiders),
  [Closing the Loop](https://github.com/scrapinghub/shub-workflow/wiki/Closing-the-Loop),
  [The Post-Crawl Data Chain](https://github.com/scrapinghub/shub-workflow/wiki/Post-Crawl-Data-Chain) and
  [Keeping It Running](https://github.com/scrapinghub/shub-workflow/wiki/Keeping-It-Running), and complete
  [Reference Architectures](https://github.com/scrapinghub/shub-workflow/wiki/Reference-Architectures) built with them.
- **Operating workflows.** [Monitors](https://github.com/scrapinghub/shub-workflow/wiki/Monitors), for aggregated
  stats and alerts over a whole workflow, and [ScanJobs](https://github.com/scrapinghub/shub-workflow/wiki/ScanJobs),
  for extracting and plotting data from many jobs.

After them, two legacy chapters describe the older approach where the spiders handle the crawl frontier themselves
through Frontera, still in use in many small projects.

The appendices are the complete reference of the library classes, starting from
[Appendix A: Classes Diagram](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-A:-Classes-Diagram), plus a
[glossary](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-H:-Glossary) of the terms used across the wiki, and how to
[set up the ScrapyCloud credentials](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-I:-Credentials-Setup) your scripts need. The tutorial chapters link to them wherever
more detail is available.

## Shub-workflow vs Airflow

Airflow is a platform with a server and multiple workers, and a set of tools for defining workflows running on them. Shub-workflow, on the other hand, is a set of tools for defining workflows
for running on ScrapyCloud, plus a suite of base classes ready to use for defining crawl workflows. ScrapyCloud is already a platform for running jobs in parallel, specialized on crawling
tasks: shub-workflow only adds what ScrapyCloud needs in order to handle workflows. So shub-workflow is a complement of ScrapyCloud, not a replacement of Airflow, and the question
"shub-workflow vs Airflow" is misplaced.

Choosing Airflow does not only mean not using shub-workflow. It means replacing, partially or totally, ScrapyCloud itself, reimplementing base components specific to crawling tasks that
ScrapyCloud already does very well, and having a specialized technical team for the maintenance and support of the Airflow servers and workers. Using Airflow along with ScrapyCloud just to
run workflows would duplicate to a great extent what ScrapyCloud already provides. The only scenario where you would prefer Airflow is when, for any reason, you decided not to use the
specialized capabilities of ScrapyCloud.

There is also a difference of model. Airflow is built around the DAG: a central scheduler runs tasks according to the dependencies of a graph. That is the same model as the shub-workflow
graph managers, which fit well short, strictly ordered sequences of steps. But, as described in
[Independent Agents and Role Separation](https://github.com/scrapinghub/shub-workflow/wiki/Independent-Agents-and-Role-Separation), complex crawl workflows scale much better without any
central graph: as independent components, each one scheduled on its own and coordinated with the others only through storage. Airflow brings nothing for that architecture. You could define
one single-task DAG per component, but then Airflow would only act as a periodic scheduler, something ScrapyCloud periodic jobs already do.

## Claude Code assistance

> **💡 Claude assistance.** shub-workflow ships a [Claude Code](https://claude.com/claude-code)
> plugin, [`shub-workflow-toolkit`](https://github.com/scrapinghub/shub-workflow/tree/master/plugins/shub-workflow-toolkit),
> whose skills teach Claude how to build, update and debug shub-workflow components — scripts, crawl and graph
> managers, issuers, monitors, the filesystem and crawl frontier tools, scanjobs programs and architecture
> diagrams. Install it as described in the [repository README](https://github.com/scrapinghub/shub-workflow#claude-code-plugin)
> and Claude will be able to assist you.

---

Next Chapter: [Workflow Fundamentals](https://github.com/scrapinghub/shub-workflow/wiki/Workflow-Fundamentals)
