--

## Script classes

![shub-workflow script class hierarchy](https://raw.githubusercontent.com/wiki/scrapinghub/shub-workflow/class_hierarchy_uml.png)

The diagram shows the script base classes and everything in shub-workflow that derives from them,
grouped by category, with the methods each class adds. The four foundational base classes are
documented in detail in
[Appendix B: Script Classes](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-B:-Script-Classes)
— their names below link to the matching section there.

### Base classes

* [**ArgumentParserScript**](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-B:-Script-Classes#argumentparserscript) - Argument parsing plus the reusable command-line "programs" shortcut (`-g`/`-v`); the base every script builds on.
* [**BaseScript**](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-B:-Script-Classes#basescript) - The workhorse: schedules spiders and scripts on ScrapyCloud and queries jobs, tags and stats.
* [**BaseLoopScript**](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-B:-Script-Classes#baseloopscript) - A `BaseScript` that runs a managed, optionally-looping work cycle (`workflow_loop()`).
* [**BaseLoopScriptAsyncMixin**](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-B:-Script-Classes#baseloopscriptasyncmixin) - Mixin that turns a loop script's cycle into an asyncio coroutine (concurrent scheduling).
* **WorkFlowManager** - Base for scripts that manage a whole workflow of jobs on ScrapyCloud (owned-jobs tracking, max running jobs, wait/resume).

### Crawl managers

* **CrawlManager** - Base code and interface for scripts that schedule spiders; also a standalone script for basic scheduling. Tracks running jobs and reacts to their outcomes.
* **PeriodicCrawlManager** - Schedules a spider with the same arguments periodically and continuously, waiting for a job to finish before scheduling the next.
* **GeneratorCrawlManager** - Schedules spider jobs from a generator of parameters, with concurrency limits and de-duplication.
* **AsyncSchedulerCrawlManagerMixin** - Async variant of the generator scheduler (mixes `BaseLoopScriptAsyncMixin` into a `GeneratorCrawlManager`) to schedule many jobs concurrently per cycle.
* **HCFCrawlManager** - Schedules spiders that read from / write to a dynamic frontier. Implemented in the separate `hcf-backend` package (a Frontera backend for Hubstorage Crawl Frontier), so it is not part of shub-workflow itself and is not shown in the diagram.

### Graph managers

* **GraphManager** - Defines a complex workflow as a directed graph of tasks, scheduling and retrying them.

### Utility scripts

* **BaseClonner** - Base code and interface for objects that clone jobs.
* **CloneJobScript** - Standalone script for cloning a job with the same or modified parameters.
* **WatchdogBaseScript** - Watches for failed or over-running jobs and raises alerts.
* **ScanJobs** - Scans ScrapyCloud jobs to extract and plot data from stats, logs, items and spider arguments (see the [ScanJobs](https://github.com/scrapinghub/shub-workflow/wiki/ScanJobs) chapter).

### Alert mixins

* **AlertSenderMixin** - Collects alert messages and dispatches them through registered sender backends.
* **SlackMixin** - Sends alerts to Slack.
* **SentryMixin** - Sends alerts to Sentry.

### Monitors

* **BaseMonitor** - Aggregates cross-job stats over a time window, computes ratios, generates reports and raises threshold alerts (see the [Monitors](https://github.com/scrapinghub/shub-workflow/wiki/Monitors) chapter).

### Issuers / consumers

* **IssuerScript** - Base for long-running scripts that consume items and issue them to output slots/files (de-duplication, batching).
* **IssuerScriptWithFileSystemInput** - An `IssuerScript` that reads its input from the filesystem.
* **IssuerScriptWithSCJobInput** - An `IssuerScript` that reads its input from ScrapyCloud jobs.

### Deliver

* **BaseDeliverScript** - Base code and interface for scripts that read and deliver items from jobs belonging to the same workflow. **Deprecated** in favour of issuers (it warns on instantiation) and will be removed in a future release — build deliveries as an `IssuerScriptWithSCJobInput` instead (see [Migrating from BaseDeliverScript](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-G:-Issuer-Classes#migrating-from-basedeliverscript)).

--

Next Chapter: [Appendix B: Script Classes](https://github.com/scrapinghub/shub-workflow/wiki/Appendix-B:-Script-Classes)
