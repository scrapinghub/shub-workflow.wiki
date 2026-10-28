#!/usr/bin/env python3
"""
Generate the shub-workflow script class-hierarchy diagram (UML style) from one editable model.

Edit MODEL below (add a class to CLASSES + an edge to EDGES) and re-run to regenerate the diagram.
Renders with Graphviz `dot`. The .dot source stays here in diagrams/; the published PNG is written
to the wiki repo root as class_hierarchy_uml.png (referenced by Appendix A).
"""
import subprocess
from pathlib import Path

HERE = Path(__file__).parent          # diagrams/
ROOT = HERE.parent                    # wiki repo root (where the published PNG goes)

# group -> (title, fill, stroke)  -- the standard draw.io swatch palette, kept to resemble the original
GROUPS = {
    "base":    ("Base classes",        "#dae8fc", "#6c8ebf"),
    "crawl":   ("Crawl managers",      "#d5e8d4", "#82b366"),
    "graph":   ("Graph managers",      "#f8cecc", "#b85450"),
    "utility": ("Utility scripts",     "#ffe6cc", "#d79b00"),
    "alerts":  ("Alert mixins",        "#e1d5e7", "#9673a6"),
    "monitor": ("Monitors",            "#b0e3e6", "#0e8088"),
    "issuer":  ("Issuers / consumers", "#fff2cc", "#d6b656"),
    "deliver": ("Deliver",             "#f5f5f5", "#666666"),
}

# id: (label, group, [methods this class ADDS])   --  "∗" marks abstract methods
CLASSES = {
    "ArgumentParserScript": ("ArgumentParserScript", "base",
                             ["add_argparser_options()", "parse_args()", "run() ∗", "PROGRAMS (-g/-v)"]),
    "BaseScript": ("BaseScript", "base",
                   ["schedule_spider()", "schedule_script()", "get_jobs()", "is_running()/is_finished()",
                    "finish()", "add_job_tags()", "get_sc_project_settings()"]),
    "BaseLoopScript": ("BaseLoopScript", "base",
                       ["workflow_loop() ∗", "on_start()", "on_close()", "base_loop_tasks()",
                        "loop_mode / max_running_time"]),
    "BaseLoopScriptAsyncMixin": ("BaseLoopScriptAsyncMixin", "base",
                                 ["async run()", "async_schedule_spider()", "async workflow_loop() ∗"]),
    "WorkFlowManager": ("WorkFlowManager", "base",
                        ["wait_for()", "resume_workflow()", "get_owned_jobs()", "max_running_jobs",
                         "generate_flow_id()"]),
    "CrawlManager": ("CrawlManager", "crawl",
                     ["schedule_spider_with_jobargs()", "check_running_jobs()", "get_job_settings()",
                      "bad_outcome_hook()", "workflow_loop()"]),
    "PeriodicCrawlManager": ("PeriodicCrawlManager", "crawl",
                             ["workflow_loop()  (fixed set / cycle)"]),
    "GeneratorCrawlManager": ("GeneratorCrawlManager", "crawl",
                              ["set_parameters_gen()", "add_job()", "can_schedule_job_with_params()"]),
    "AsyncSchedulerCrawlManagerMixin": ("AsyncSchedulerCrawlManagerMixin", "crawl",
                                        ["async workflow_loop()  (async scheduler)"]),
    "HCFSeedsCrawlManager": ("HCFSeedsCrawlManager", "crawl",
                             ["ENABLED_SPIDERS / SLOT_SPLITS", "read_seeds()", "filter_out_seed()",
                              "process_seeds()", "build_schedule_args()", "on_empty_frontier()"]),
    "GraphManager": ("GraphManager", "graph",
                     ["configure_workflow()", "run_job()", "run_pending_jobs()", "handle_retry()",
                      "bad_outcome_hook()"]),
    "BaseClonner": ("BaseClonner", "utility",
                    ["clone_job()", "is_cloned()", "schedule_generic()", "job_params_hook()"]),
    "CloneJobScript": ("CloneJobScript", "utility", ["run()"]),
    "WatchdogBaseScript": ("WatchdogBaseScript", "utility",
                           ["check_failed_scripts()", "check_running_spider_jobs()", "send_alert()"]),
    "FrontierTool": ("FrontierTool", "utility",
                     ["add_seeds()", "move_slot()", "dump_slot()", "count_slot()", "delete_slot()"]),
    "ScanJobs": ("ScanJobs", "utility",
                 ["scan_jobs()", "filter_stats_pattern()", "filter_log_pattern()", "run()"]),
    "AlertSenderMixin": ("AlertSenderMixin", "alerts",
                         ["append_message()", "register_sender_method()", "send_messages()"]),
    "SlackMixin": ("SlackMixin", "alerts", ["(Slack backend)"]),
    "SentryMixin": ("SentryMixin", "alerts", ["(Sentry backend)"]),
    "BaseMonitor": ("BaseMonitor", "monitor",
                    ["check_spiders()", "check_scripts_stats()", "check_script_logs()",
                     "run_stats_ratios()", "generate_report()", "run()"]),
    "IssuerScript": ("IssuerScript", "issuer",
                     ["process_item()", "issue_item()", "get_output_slot_for_item()", "send_file()",
                      "process_input()", "workflow_loop()"]),
    "IssuerScriptWithFileSystemInput": ("IssuerScriptWithFileSystemInput", "issuer",
                                        ["get_new_inputs()  (filesystem)", "process_input()"]),
    "IssuerScriptWithSCJobInput": ("IssuerScriptWithSCJobInput", "issuer",
                                   ["get_new_inputs()  (SC jobs)", "process_input()"]),
    "BaseDeliverScript": ("BaseDeliverScript", "deliver",
                          ["get_delivery_spider_jobs()", "process_spider_jobs()", "on_item()",
                           "is_seen_item()", "workflow_loop()"]),
}

# (parent, child, kind)   kind: "ext" = subclass (generalization), "mix" = combined-as-mixin (dashed)
EDGES = [
    ("ArgumentParserScript", "BaseScript", "ext"),
    ("BaseScript", "BaseLoopScript", "ext"),
    ("BaseScript", "BaseClonner", "ext"),
    ("BaseScript", "ScanJobs", "ext"),
    ("BaseScript", "FrontierTool", "ext"),
    ("BaseScript", "AlertSenderMixin", "ext"),
    ("BaseLoopScript", "WorkFlowManager", "ext"),
    ("BaseLoopScript", "IssuerScript", "ext"),
    ("BaseLoopScript", "BaseDeliverScript", "ext"),
    ("BaseLoopScript", "BaseLoopScriptAsyncMixin", "mix"),
    ("WorkFlowManager", "CrawlManager", "ext"),
    ("WorkFlowManager", "GraphManager", "ext"),
    ("CrawlManager", "PeriodicCrawlManager", "ext"),
    ("CrawlManager", "GeneratorCrawlManager", "ext"),
    ("GeneratorCrawlManager", "HCFSeedsCrawlManager", "ext"),
    ("BaseLoopScriptAsyncMixin", "AsyncSchedulerCrawlManagerMixin", "ext"),
    ("GeneratorCrawlManager", "AsyncSchedulerCrawlManagerMixin", "mix"),
    ("BaseClonner", "CloneJobScript", "ext"),
    ("BaseClonner", "WatchdogBaseScript", "ext"),
    ("AlertSenderMixin", "SlackMixin", "ext"),
    ("AlertSenderMixin", "SentryMixin", "ext"),
    ("AlertSenderMixin", "BaseMonitor", "ext"),
    ("IssuerScript", "IssuerScriptWithFileSystemInput", "ext"),
    ("IssuerScript", "IssuerScriptWithSCJobInput", "ext"),
]


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def uml_node(cid: str) -> str:
    label, group, methods = CLASSES[cid]
    fill = GROUPS[group][1]
    meths = "<BR ALIGN=\"LEFT\"/>".join("+ " + esc(m) for m in methods) + '<BR ALIGN="LEFT"/>'
    return (f'  "{cid}" [label=<'
            f'<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="5">'
            f'<TR><TD BGCOLOR="{fill}"><B>{esc(label)}</B></TD></TR>'
            f'<TR><TD ALIGN="LEFT" BALIGN="LEFT">{meths}</TD></TR></TABLE>>];\n')


def gen_uml() -> str:
    out = ['digraph G {', '  rankdir=TB; nodesep=0.45; ranksep=0.85; splines=polyline;',
           '  graph [fontname="Helvetica"]; node [shape=plaintext, fontname="Helvetica", fontsize=10];']
    leg = "".join(f'<TR><TD BGCOLOR="{f}" ALIGN="LEFT">{esc(t)}</TD></TR>' for t, f, _ in GROUPS.values())
    out.append(f'  "legend" [label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="3">'
               f'<TR><TD><B>Categories</B></TD></TR>{leg}'
               f'<TR><TD ALIGN="LEFT"><I>∗ = abstract method</I></TD></TR></TABLE>>];')
    for c in CLASSES:
        out.append(uml_node(c))
    for parent, child, kind in EDGES:
        if kind == "mix":
            out.append(f'  "{parent}" -> "{child}" [dir=back, arrowtail=onormal, style=dashed, color="#888888"];')
        else:  # UML generalization: hollow triangle at the parent (superclass) end
            out.append(f'  "{parent}" -> "{child}" [dir=back, arrowtail=onormal, color="#333333"];')
    out.append('}')
    return "\n".join(out)


if __name__ == "__main__":
    dot = HERE / "class_hierarchy_uml.dot"
    png = ROOT / "class_hierarchy_uml.png"
    dot.write_text(gen_uml())
    subprocess.run(["dot", "-Tpng", str(dot), "-o", str(png)], check=True)
    print(f"wrote {dot} and {png}")
