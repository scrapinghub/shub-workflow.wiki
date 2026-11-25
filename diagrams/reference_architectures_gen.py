#!/usr/bin/env python3
"""Model of the five diagrams of the Reference-Architectures wiki page.

    python3 diagrams/reference_architectures_gen.py

writes diagrams/<name>.dot and the published <name>.png in the wiki root. Requires Graphviz (`neato`).
`diagram_engine.py` is a verbatim copy of the one shipped by the shub-workflow-diagrams skill: never edit it.
"""
from pathlib import Path

from diagram_engine import MUTED, band, border, box, column, free, render, stack, storage, top, waypoint

HERE = Path(__file__).parent
ROOT = HERE.parent


PERIODIC_SPIDERS = {
    "name": "arch_periodic_spiders",
    "title": "A. Periodic crawl of many independent spiders",
    "stages": [
        top(
            {
                "registry": storage("project spiders\n(and their tags)", align=("health", "crawl")),
                "delivered": storage("delivery bucket", align="spiders"),
            }
        ),
        band(
            "health",
            "BROKEN SPIDERS CHECK",
            {"bs": box("broken spiders check", col=0), "wp_h": waypoint(col=0, dminor=90)},
            role=["Run periodically", "Tag deactivated the spiders with no items in their last jobs", "Notify"],
        ),
        band(
            "crawl",
            "CRAWL MANAGER",
            {"cm": box("crawl manager", col=0), "wp_c": waypoint(col=0, dminor=90)},
            role=["Started daily by a periodic job", "One job per active spider", "Retry failed jobs", "Finish when all are done"],
        ),
        band(
            "spiders",
            "SPIDER JOBS",
            {"sp": stack("site spider", col=0), "wp_s": waypoint(col=0, dminor=90)},
            role=["One spider per site", "Check their own items", "Deliver one file directly"],
        ),
    ],
    "edges": [
        ("bs", "registry", "", "thick"),
        ("registry", "cm", "", "thick"),
        ("cm", "sp", "", "thin"),
        ("sp", "delivered", "", "trunk"),
        ("sp", "wp_s", "", "dashed", {"arrowhead": "none"}),
        ("wp_s", "wp_c", "", "dashed", {"arrowhead": "none"}),
        ("wp_c", "wp_h", "", "dashed", {"arrowhead": "none"}),
        ("wp_h", "bs", "", "dashed"),
    ],
    "annotations": [
        {"text": "item counts of the finished jobs", "at": "wp_c", "dx": 0, "dy": -12, "just": 0},
    ],
}


REQUEST_DRIVEN = {
    "name": "arch_request_driven",
    "title": "B. Request-driven batch crawling",
    "stages": [
        top(
            {
                "requests": storage("requests folder\n(S3)", align="intake"),
                "frontier": storage("frontier\n(hubstorage)", align="request_flow"),
                "delivered": storage("delivery bucket", align="spiders"),
                "history": storage("run history\n(collection)", align="stats"),
            }
        ),
        band(
            "intake",
            "INTAKE",
            column([("poller", "request poller"), ("claimer", "request scheduler")], col=0),
            role=["Run periodically", "Claim each new request file", "Start one workflow per request"],
        ),
        band(
            "request_flow",
            "PER-REQUEST GRAPH MANAGER",
            column([("feeder", "frontier feeder"), ("cm", "crawl manager")], col=0),
            role=[
                "Load the request rows into a frontier slot",
                "Crawl manager: one job per site, at most one per site at a time",
                "On close: complete the request, notify",
            ],
        ),
        band(
            "spiders",
            "SPIDER JOBS",
            {"sp": stack("site spider", col=0)},
            role=["Crawl one site", "Deliver directly through item pipelines"],
        ),
        band(
            "stats",
            "STATS",
            {"stats": box("stats collector", col=0)},
            role=["Run periodically", "Store the stats of each finished job", "Detect item drops"],
        ),
        band(
            "alerts",
            "WEEKLY ALERTS",
            column([("classify", "classify alerts"), ("send", "send reports")], col=0),
            role=["A short graph manager", "Classify, then send"],
        ),
    ],
    "edges": [
        ("requests", "poller", "", "thin"),
        ("claimer", "feeder", "", "thick"),
        ("feeder", "frontier", "", "thick"),
        ("frontier", "cm", "", "thick"),
        ("cm", "sp", "", "thin"),
        ("sp", "delivered", "", "trunk"),
        ("sp", "stats", "", "thin"),
        ("stats", "history", "", "thick"),
        ("stats", "classify", "", "thin"),
    ],
}


DISCOVERY_LOOP = {
    "name": "arch_discovery_loop",
    "title": "C. Self-replenishing discovery loop",
    "stages": [
        top(
            {
                "frontier": storage("seeds frontier\n(hubstorage)", align=("crawlmanagers", "consumer")),
                "delivered": storage("delivery bucket", align="deduplicators"),
                "wp_frontier": waypoint(align="crawlmanagers"),
                "border_crawlmanagers": border(align="crawlmanagers"),
                "border_consumer": border(align="consumer"),
                "wp_seeds_written": waypoint(align="consumer"),
            }
        ),
        band(
            "crawlmanagers",
            "CRAWL MANAGERS",
            {"cm": stack("crawl manager", col=0)},
            role=["One per spider", "Read seeds", "Adapt speed to the site errors"],
        ),
        band(
            "spiders",
            "SPIDER JOBS",
            {"sp": stack("spider job", col=0)},
            role=["Crawl listings from seeds", "Yield items carrying new seeds"],
        ),
        band(
            "consumer",
            "CONSUMER",
            {"co": box("consumer", col=0)},
            role=["One for all the sources", "Write new seeds back", "Partition items by id hash"],
        ),
        free({"slots": storage("10 slots", col=0)}),
        band(
            "deduplicators",
            "DEDUPLICATORS",
            {"dd": stack("deduplicator", col=0)},
            role=["One per slot", "~1B items bloom filter each", "Their output is the delivery"],
        ),
    ],
    "edges": [
        ("frontier", "wp_frontier", "", "bus", {"arrowhead": "none"}),
        ("wp_frontier", "border_crawlmanagers", "", "bus"),
        ("border_consumer", "wp_seeds_written", "", "bus", {"arrowhead": "none"}),
        ("wp_seeds_written", "frontier", "", "bus"),
        ("cm", "sp", "", "thin"),
        ("sp", "co", "", "thick"),
        ("co", "slots", "", "dashed"),
        ("slots", "dd", "", "thick"),
        ("dd", "delivered", "", "trunk"),
    ],
}


DOWNLOAD_PIPELINE = {
    "name": "arch_download_pipeline",
    "title": "D. Discovery, filtering, download and delivery",
    "stages": [
        top(
            {
                "frontier": storage("seeds frontier\n(hubstorage)", align=("crawl", "consumers")),
                "filters_def": storage("customer filters", align="perslot"),
                "delivered": storage("delivery bucket", align="delivery"),
                "wp_frontier": waypoint(align="crawl"),
                "border_crawl": border(align="crawl"),
                "border_consumers": border(align="consumers"),
                "wp_seeds_written": waypoint(align="consumers"),
            }
        ),
        band(
            "crawl",
            "CRAWL",
            column([("cm", "crawl managers"), ("sp", "spider jobs")], col=0),
            role=["Crawl managers read seeds", "Spiders discover items and seeds"],
        ),
        band(
            "consumers",
            "CONSUMERS",
            {"co": stack("consumer", col=0, repeat=2)},
            role=["One per source, big sources split", "Write seeds back", "Partition by id hash"],
        ),
        band(
            "perslot",
            "PER-SLOT STAGES",
            column([("fi", "filter"), ("dd", "deduplicator")], col=0),
            role=["One of each per slot", "Apply the customer filters", "Persistent dedup"],
        ),
        band(
            "balancer",
            "BALANCER",
            {"ba": box("balancer", col=0)},
            role=["Batches per source and filter"],
        ),
        free({"queue": storage("download queue", col=0), "wp_retry_q": waypoint(col=0, dminor=90)}),
        band(
            "downloaders",
            "DOWNLOADERS",
            column([("dcm", "downloader manager"), ("dsp", "downloader jobs")], col=0),
            role=["Claim one batch per source in turn", "Slow down on bans"],
        ),
        band(
            "delivery",
            "DELIVERY",
            {"dl": box("delivery", col=0), "wp_retry_dl": waypoint(col=0, dminor=90)},
            role=["Run periodically", "One file per downloader job", "Requeue recoverable failures"],
        ),
    ],
    "edges": [
        ("frontier", "wp_frontier", "", "bus", {"arrowhead": "none"}),
        ("wp_frontier", "border_crawl", "", "bus"),
        ("border_consumers", "wp_seeds_written", "", "bus", {"arrowhead": "none"}),
        ("wp_seeds_written", "frontier", "", "bus"),
        ("sp", "co", "", "thick"),
        ("co", "fi", "", "dashed"),
        ("filters_def", "fi", "", "thin"),
        ("dd", "ba", "", "thick"),
        ("ba", "queue", "", "thick"),
        ("queue", "dcm", "", "thick"),
        ("dsp", "dl", "", "thick"),
        ("dl", "delivered", "", "trunk"),
        ("dl", "wp_retry_dl", "", "dashed", {"arrowhead": "none"}),
        ("wp_retry_dl", "wp_retry_q", "", "dashed", {"arrowhead": "none"}),
        ("wp_retry_q", "queue", "", "dashed"),
    ],
    "annotations": [
        {"text": "retry batches", "at": "wp_retry_q", "dx": 20, "dy": -12, "just": -1},
    ],
}


TWO_TIER = {
    "name": "arch_two_tier",
    "title": "E. Two-tier discovery and extraction",
    "stages": [
        top(
            {
                "branch": storage("branch seeds\n(hubstorage)", align=("discovery", "dconsumer")),
                "leaf": storage("leaf seeds\n(hubstorage)", align=("dconsumer", "extraction")),
                "delivered": storage("delivery bucket", align="delivery"),
            }
        ),
        band(
            "discovery",
            "DISCOVERY",
            {"ds": stack("discovery job", col=0)},
            role=["Fed with branch seeds", "Throttled by the download queue"],
        ),
        band(
            "dconsumer",
            "DISCOVERY CONSUMER",
            {"dco": box("discovery consumer", col=0)},
            role=["Only writes seeds", "Branch seeds loop back", "Leaf seeds go to extraction"],
        ),
        band(
            "extraction",
            "EXTRACTION",
            {"ex": stack("extraction job", col=0)},
            role=["Fed with leaf seeds", "Extract each item"],
        ),
        band(
            "chain",
            "DATA CHAIN",
            column([("eco", "extraction consumer"), ("edd", "deduplicator"), ("red", "reducer")], col=0),
            role=["Filter and identify", "Persistent dedup", "Optional: best version only"],
        ),
        free({"queue": storage("download queue", col=0)}),
        band(
            "downloaders",
            "DOWNLOADERS",
            column([("dcm", "downloader manager"), ("dsp", "downloader job")], col=0),
            role=["Claim batches by move", "Download the images"],
        ),
        band(
            "delivery",
            "DELIVERY",
            {"dl": box("delivery", col=0)},
            role=["Join each item with its images"],
        ),
    ],
    "edges": [
        ("branch", "ds", "", "thick"),
        ("ds", "dco", "", "thick"),
        ("dco", "branch", "", "thick"),
        ("dco", "leaf", "", "thick"),
        ("leaf", "ex", "", "thick"),
        ("ex", "eco", "", "thick"),
        ("red", "queue", "", "thick"),
        ("queue", "dcm", "", "thick"),
        ("dsp", "dl", "", "thick"),
        ("dl", "delivered", "", "trunk"),
    ],
    "annotations": [],
}


if __name__ == "__main__":
    render([PERIODIC_SPIDERS, REQUEST_DRIVEN, DISCOVERY_LOOP, DOWNLOAD_PIPELINE, TWO_TIER], dot_dir=HERE, png_dir=ROOT)
