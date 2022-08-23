Previous Chapter: [Graph Managers](https://github.com/scrapinghub/shub-workflow/wiki/Graph-Managers)

---

The first concept that need to be grasped is that there is not a generic way to resume every workflow. Resuming actions depend on the specific application. However,
there are some generic basic resuming actions that are common to all cases. And there are common approaches that can be taken on each one in order to minimize the
custom resuming engineering and maximize the usefulness of the support provided by shub-workflow library.

The basic units of a workflow are tasks. And each task execution can span along one or more ScrapyCloud jobs, each successive one being the resuming of the previous one.

In order to resume a task execution that for any reason has stopped, the new job must have the same name and flow id of the stopped one. So, these two properties
identify uniquely a specific task execution, regardless how many ScrapyCloud jobs were necessary to execute it. When a task execution job starts, the first thing it will
do is to check whether there is already a job with these two parameters with the same value. If the new job don't have a flow id, then it is assumed that it is not
a resuming.
