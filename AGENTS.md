# Working in this repository

Read [README.md](README.md) for what this supplement is and how it is built.

## Dividing work among models

Any piece of work here may be coordinated and split into parts small enough that each part goes to the agent whose capabilities fit it. This is about which LLM does what. The aim is a matched split, not the most agents: a cheap model on a task it can do reliably, a stronger model where judgement is needed, and an independent review over both.

**Roles.**

| Role | Typical model | Gets | Never does |
| --- | --- | --- | --- |
| **Orchestrator** | the strongest model in the session | the whole task; splits it; reserves identifiers; creates branches and records; runs validators and tests; commits and pushes; merges reports | delegates a decision that belongs to the author |
| **Executor** | small, fast model (e.g. Haiku) | one precise packet: named files, named sections, the exact change, the facts it may use | git, builds, record creation, editing outside its packet, inventing numbers |
| **Writer and reader** | mid-tier model (e.g. Sonnet) | reading sources into a facts file; drafting one coherent document from facts | review of its own output |
| **Reviewer** | strongest model (e.g. Opus), not the one that wrote | read-only check of a wave against the facts, the rules and the intent | edits; it reports defects by severity (critical / should-fix / nit) with exact corrections |
| **Red team** | strongest model | asks whether the result itself presumes an answer, or claims more than its evidence | edits |

**Rules for a split.**

1. **Facts first.** Before executors write, one file of verified facts (sources with reading level, DOIs checked, quotes exact) is made and reviewed. Executors cite only from it; what is not in it is written as house wording or not at all.
2. **One file, one owner per wave.** No two agents edit the same file at the same time. Records that take identifiers are created by the orchestrator, never by parallel agents.
3. **Precise packets.** Each executor prompt names the file, the section, the exact text or its required content, the marker convention of the repository, and the report it must return (file, section, one sentence per change). A packet that needs judgement goes to a stronger model, not to an executor with a vague brief.
4. **Read-only means read-only.** Executors may use read-only commands to find things; they never run git, builds or record tools.
5. **Few at once.** At most about five agents run in parallel; work proceeds in waves, each followed by validation.
6. **Every wave is reviewed by a model that did not write it.** An audit by executors is sample-checked (about 10% of rows); above about 15% errors, that part is redone.
7. **Known failure modes of small models**, to check for in review:
   - editing generated files,
   - writing into the wrong file (a summary instead of the record),
   - forcing a single answer where the honest answer is "ambiguous",
   - inserting notes inside tables, headings or front matter,
   - inventing content where the brief had a gap,
   - writing version numbers on research branches.
8. **Record the split.** A split that outlives the session is a task (or a plan file) naming the packets, their owners and their reviews, so that another session can resume it.
9. **The author's part stays the author's.** A change of formulation, a release, or anything listed as the author's is decided by the author, or explicitly delegated, and the delegation is recorded.
