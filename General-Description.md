Previous Chapter: [Table of Contents and Introduction](https://github.com/scrapinghub/shub-workflow/wiki/Home)

--

# General Description

## Script classes


![](https://raw.githubusercontent.com/wiki/scrapinghub/shub-workflow/scripts.drawio.png)
<img src="https://raw.githubusercontent.com/wiki/scrapinghub/shub-workflow/scripts.drawio.png" width="100%"/>

### Base classes

* **ArgumentParserScript** - Provides a standard interface for any script that needs to parse arguments
* **BaseScript** - Provides methods for any script that schedules others scripts and spiders on ScrapyCloud
* **WorkFlowManager** - Provides a standard interface for scripts that manage workflows running on ScrapyCloud

### Utility classes

* **DeliverScript** - Provides base code and interface for scripts that read and deliver items from jobs under same workflow.
* **BaseClonner** - Provides base code and interface for scripts that clone jobs
* **CloneJobScript** - Standalone script for clonning jobs with exactly the same or modified parameters.

### Crawl Managers

* **CrawlManager** - Provides base code and interface for scripts that manage scheduling of spiders. It is also a standalone script for basic spider scheduling.
* **PeriodicCrawlManager** - Schedules a spider with same arguments periodically and continuously, waiting for a job to finish before scheduling the next.
* **GeneratorCrawlManager** - Schedules spider jobs according to a generator of parameters.

### Graph Manager

* **GraphManager** - Allows to define a complex workflow by defining a directed graph of tasks.

--

Next Chapter: [Crawl Managers](https://github.com/scrapinghub/shub-workflow/wiki/Crawl-Managers) 
