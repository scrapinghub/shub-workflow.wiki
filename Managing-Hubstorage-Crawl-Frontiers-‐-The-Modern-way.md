
Previous Chapter: [Managing Hubstorage Crawl Frontiers](https://github.com/scrapinghub/shub-workflow/wiki/Managing-Hubstorage-Crawl-Frontiers)

---


Handling crawl frontier with `frontera` and `scrapy-frontera` libraries has been usually a pain in some complex projects. Maintainability and traceability are also complex when the spider
is the component that handles the frontier, either for reading or writing it. `scrapy-frontera` itself hasn't been definitively able to transparently replace scrapy memory and disk queues
by the hubstorage crawl frontier (HCF) for all use cases. There have always been some limitations and the effort to overcome them has lead to a quite complex underlying logic and, in some cases,
usability.

For legacy we conserve the documents related to `frontera` + `scrapy-frontera` approach:

[Managing Hubstorage Crawl Frontiers with Frontera](https://github.com/scrapinghub/shub-workflow/wiki/Managing-Hubstorage-Crawl-Frontiers-with-Frontera)

In this document we start to describe a different approach for relying on the hcf frontier, by full leveraging on shub-workflow. These approaches has in common that the spider doesn't
have awareness of the HCF, so you don't need to design or redesign a spider logic based on the HCF handling logic. Under these approaches, other workflow components, like the already described
crawl managers, will take care of reading seeds from the frontier and pass them via arguments to short lived spider jobs. The spider doesn't necessarily need to receive a url. It can build it from
the received seeds. And it doesn't know anything about the HCF frontier. The frontier writing role is also separated from the spider. This task will be taken over by a consumer that scans all
finished jobs items (or even logs, or requests) and extracts new seeds from them. In general one main problem of frontier writing is that only one process can write in a given time, and that fact
also contributes to a more complex and less transparent design when the spiders assume this role.

[WIP]

---

Next Chapter: [Monitors](https://github.com/scrapinghub/shub-workflow/wiki/Monitors)
